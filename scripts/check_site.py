"""Validate generated pages, local links/assets and preserved source content."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree
import json
import re
from html import escape
from build_site import (CONTI_MBB_ID, CONTI_MBB_ROUTE, PRODUCT_DETAIL_ROUTES, STRIP_COAT_ID, STRIP_COAT_ROUTE,
                        asset, brand_browser_data, brand_destination, canonical_route, category_products,
                        category_photos, range_title, resolve_brand_product, tds_documents)

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "site/data.json").read_text(encoding="utf-8"))
TEAM = json.loads((ROOT / 'site/data/team.json').read_text(encoding='utf-8-sig'))['teamMembers']
for category in DATA['categories']:
    for item in category['items']:
        if 'name' not in item:
            item['name'] = next(p['name'] for p in DATA['products'] if p['slug'] == item['product_slug'])



class Document(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.text = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)

    def elements(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


def resolve(path):
    target = ROOT / unquote(path.lstrip("/"))
    if target.is_dir():
        return target / "index.html"
    if target.is_file():
        return target
    return target.with_suffix(".html")


def normalized(text):
    return ' '.join(Document(text).text).split()


def check_image_path(path):
    """Windows resolves case-insensitively; production assets must match exactly."""
    current = ROOT
    for part in unquote(path).lstrip('/').split('/'):
        assert part in {child.name for child in current.iterdir()}, f'Image path case mismatch or missing asset: {path}'
        current /= part
    assert current.is_file(), f'Image is not a file: {path}'


def check():
    landings = DATA['category_landings']
    routes = {identity: f'/products/{landing["slug"]}/' for identity, landing in landings.items()}
    direct_routes = set(routes.values()) | set(PRODUCT_DETAIL_ROUTES.values())
    retired = {ROOT / 'products' / p['slug'] / 'index.html' for p in DATA['products']
               if f'/products/{p["slug"]}/' not in direct_routes}
    pages = [file for file in ROOT.rglob("*.html") if 'site' not in file.relative_to(ROOT).parts and '.git' not in file.parts and file != ROOT / 'about/team/index.html' and file not in retired]
    docs = {file: Document(file.read_text(encoding="utf-8")) for file in pages}
    for file, doc in docs.items():
        label = str(file.relative_to(ROOT))
        ids = [attrs['id'] for _, attrs in doc.tags if 'id' in attrs]
        assert len(ids) == len(set(ids)), f'Duplicate IDs: {label}'
        assert len(doc.elements('h1')) == 1, f'Expected one main heading: {label}'
        assert len(doc.elements('main')) == 1, f'Missing main landmark: {label}'
        assert any(a.get('name') == 'description' for a in doc.elements('meta')), f'Missing description: {label}'
        assert any(a.get('rel') == 'canonical' for a in doc.elements('link')), f'Missing canonical: {label}'
        assert any(a.get('id') == 'mainNav' for a in doc.elements('nav')), f'Missing shared navigation: {label}'
        for tag, attrs in doc.tags:
            value = attrs.get('href') if tag in ['a', 'link'] else attrs.get('src') if tag in ['img', 'script'] else None
            if not value or urlsplit(value).scheme or value.startswith('//'):
                continue
            link = urlsplit(value)
            target = resolve(link.path) if link.path else file
            assert target.is_file(), f'Broken local reference {value} in {label}'
            if link.fragment and target.suffix == '.html':
                target_ids = [a.get('id') for _, a in docs.get(target, Document(target.read_text(encoding='utf-8'))).tags]
                assert unquote(link.fragment) in target_ids, f'Broken fragment {value} in {label}'
        for a in doc.elements('a'):
            if a.get('target') == '_blank':
                assert {'noopener', 'noreferrer'} <= set(a.get('rel', '').split()), f'Unsafe external link: {label}'

    assert not (ROOT / 'products.html').exists(), 'Duplicate Products output returned'
    overview = (ROOT / 'products/index.html').read_text(encoding='utf-8')
    assert len(pages) == 4 + len(DATA['brand_portfolios']) + len(direct_routes), 'Expected one HTML file per canonical page'
    home = (ROOT / 'index.html').read_text(encoding='utf-8')
    lookup = json.loads(re.search(r'<script id="productEnquiryData" type="application/json">(.*?)</script>', home, re.S)[1])
    for product in DATA['products']:
        identity = product['slug']
        assert lookup[identity] == product['name']
        if f'/products/{identity}/' in direct_routes:
            continue
        legacy = (ROOT / 'products' / identity / 'index.html').read_text(encoding='utf-8')
        assert 'window.location.replace(' in legacy and f'/products/?productId={identity}#contactForm' in legacy
        assert 'product-detail-grid' not in legacy
    for file, doc in docs.items():
        source = file.read_text(encoding='utf-8')
        assert json.loads(re.search(r'<script id="productEnquiryData" type="application/json">(.*?)</script>', source, re.S)[1]) == lookup
        for link in doc.elements('a'):
            if link.get('data-enquiry-id'):
                identity = link['data-enquiry-id']
                assert identity in lookup, f'Unknown product enquiry ID: {identity}'
                assert link['href'] == '/products/?productId=' + identity + '#contactForm'
            href = link.get('href', '')
            assert href in direct_routes or not re.fullmatch(r'/products/[^/?#]+/?', href), 'Unexpected product-detail route'
    assert 'class="catalog-grid"' not in overview, 'Large product grid returned to portfolio'
    assert 'class="cat-block portfolio-category"' not in overview, 'Separate category browser returned'
    overview_doc = Document(overview)
    assert 'Browse by Category' not in overview and 'category-navigation' not in overview
    overview_routes = {a.get('href') for a in overview_doc.elements('a')}
    assert not (set(routes.values()) - {routes[STRIP_COAT_ID]}).intersection(overview_routes)
    expected_products = {
        'blankets': {'image-image-sunrise', 'image-image-print-master-blue', 'image-print-master-green',
                     'image-web-master-green', 'mtech-active-sf', 'mtech-magnum-sf', 'mtech-active-prime',
                     'sava-privilege', 'sava-privilege-uv-black', 'sava-privilege-topaz',
                     'conti-mbb-kba-genius', 'coating-blanket'},
        'strip-plate': {'strip-plate', 'spot-coating-plate'},
        'underpacking': {'mpack-underpacking', 'm3z-underpacking', 'pavan-superpack-underpacking'},
        'chemicals': {'mtech-wash-nw', 'mtech-fount-nw', 'chemicals'},
        'roller-maintenance-products': {'roller-maintenance-products', 'blanket-roller-washes', 'maintenance-solutions'},
    }
    manufacturers = {brand['id']: brand_destination(brand) for brand in DATA['brands']}
    seen_products = set()
    for identity, route in routes.items():
        doc = docs[resolve(route)]
        assert not any(a.get('id') == 'categoryProducts' for _, a in doc.tags), f'Standalone Product Range: {route}'
        source = resolve(route).read_text(encoding='utf-8')
        assert '<h2 id="categoryBrands">Brands</h2>' in source
        assert 'View products' not in source and 'category-manufacturer-products' not in source
        logos = [a for a in doc.elements('a') if 'category-manufacturer' in a.get('class', '').split()]
        landing = landings[identity]
        heading = escape(landing['title'])
        assert f'<h1>{heading}</h1>' in source
        assert f'<span aria-current="page">{heading}</span>' in source
        assert f'<title>{heading} | Chemo Graphic International</title>' in source
        assert any(a.get('property') == 'og:title' and a.get('content') == landing['title'] + ' | Chemo Graphic International'
                   for a in doc.elements('meta'))
        photos = category_photos(landing)
        settings = [a for _, a in doc.tags if 'data-slides' in a]
        if len(photos) > 1:
            assert len(settings) == 1
            photo_elements = json.loads(settings[0]['data-slides'])
            assert [unquote(img['src']) for img in photo_elements] == ['/assets/img/' + p['image'] for p in photos]
        else:
            assert not settings and 'hero-slide-arrow' not in source
            if photos:
                assert '/assets/img/' + photos[0]['image'] in unquote(source)
        assert 'category-photo-note' not in source and 'category-photo-grid' not in source
        if identity == 'blankets':
            assert any(img['id'] == CONTI_MBB_ID for img in photo_elements)
        groups = category_products(landing)
        brands = dict.fromkeys(brand for brand in groups if brand)
        for related in landing.get('related', []):
            brands.update(dict.fromkeys(brand for brand in category_products(landings[related]) if brand))
        destinations = [manufacturers[brand] for brand in brands]
        assert [a['href'] for a in logos] == [url.rstrip('/') + '/' if url.startswith('/brands/') else url
                                             for url in destinations]
        assert all(a.get('target') == '_blank' for a in logos if a['href'].startswith('https://'))
        range_actions = [a for a in doc.elements('a') if 'data-enquiry-range' in a]
        names = {brand['id']: brand.get('browser_name', brand['name']) for brand in DATA['brands']}
        contexts = [f'{names[brand]} {landing["title"]}' for brand in brands] or [landing['title']]
        assert [a['data-enquiry-range'] for a in range_actions] == contexts
        assert all(unquote(a['href']) == f'?range={context}#contactForm'
                   for a, context in zip(range_actions, contexts))
        assert source.count('>Enquire</a>') == len(contexts)
        detail_id = landing.get('detail_product_id')
        assert [a['data-enquiry-id'] for a in doc.elements('a') if 'data-enquiry-id' in a] == (
            [detail_id] if detail_id else [])
        if detail_id:
            assert 'class="product-detail-grid"' in source
        products = {product for group in groups.values() for product in group}
        assert products and expected_products.get(identity, set()) <= products
        assert not seen_products.intersection(products), f'Duplicate catalogue assignment: {route}'
        seen_products.update(products)
    brand_family_variants = {
        'image-creasing-matrix-pvc-medium-run', 'image-creasing-matrix-presspan-long-run',
        'image-creasing-matrix-fiber-extra-long-run'
    }
    assert seen_products == set(lookup) - {'blankets', 'underpacking'} - brand_family_variants, 'Product missing from category navigation'
    assert {'conti-mbb-kba-genius'} <= set(category_products(landings['blankets'])['continental'])
    continental_url = next(b['url'] for b in DATA['brands'] if b['id'] == 'continental')
    assert continental_url == 'https://www.continental-industry.com/global/en/products-solutions/elastomer-coating/printing-solutions/offset/conti-air'
    assert not (ROOT / 'brands/continental/index.html').exists()
    assert not any(p['brand'] == 'continental' for p in DATA['brand_portfolios'])
    mbb = next(p for p in DATA['products'] if p['slug'] == 'conti-mbb-kba-genius')
    assert mbb['catalogue'] == 'printing-blankets' and mbb['manufacturer'] == 'continental'
    assert mbb['name'] == 'Conti MBB (Metalback Blanket) for KBA Genius Machine'
    assert [brand['id'] for brand in DATA['brands'] if brand['name'].casefold() in {'conti', 'continental', 'continental ag'}] == ['continental']
    detail = resolve(CONTI_MBB_ROUTE).read_text(encoding='utf-8')
    assert mbb['name'] in detail and mbb['description'] in detail
    home_mbb = next(img for img in Document(home).elements('img') if img.get('alt') == mbb['name'])
    detail_mbb = next(img for img in Document(detail).elements('img') if img.get('alt') == mbb['name'])
    assert detail_mbb['src'] == home_mbb['src']
    assert unquote(detail_mbb['src']) == '/assets/img/' + mbb['image']
    assert '/assets/img/product-placeholder.svg' not in detail
    assert 'class="product-detail-grid"' in detail and 'class="detail-description"' in detail and 'Enquire About This Product' in detail
    assert 'href="/products/printing-blankets/">Offset Printing Blankets</a>' in detail
    assert f'Manufacturer: <a class="text-link" href="{continental_url}" target="_blank" rel="noopener noreferrer">Continental</a>' in detail
    assert 'class="product-detail-brand"' not in detail
    card = re.search(r'<a class="category-manufacturer" href="([^"]+)"([^>]+)>.*?</a>', detail, re.S)
    assert card and card[1] == continental_url
    assert 'target="_blank"' in card[2] and '/assets/img/Conti.png' in card[0]
    assert detail.index('<h2>Brands</h2>') > detail.index('</section>')
    assert f'data-enquiry-range="Continental {mbb["name"]}"' in detail
    assert len([a for a in Document(detail).elements('a') if a.get('data-enquiry-id') == CONTI_MBB_ID]) == 1
    coating_page = docs[resolve(routes[STRIP_COAT_ID])]
    strip_logos = [a for a in coating_page.elements('a') if a.get('class') == 'category-manufacturer']
    coating_brand_urls = {brand['id']: brand_destination(brand) for brand in DATA['brands']}
    assert [a['href'] for a in strip_logos] == [coating_brand_urls['mtech'], coating_brand_urls['strip-plate']]
    assert all(a.get('target') == '_blank' for a in strip_logos)
    assert lookup[STRIP_COAT_ID] == 'Strip Coat Poly Plate'
    assert any(a.get('data-enquiry-id') == STRIP_COAT_ID for a in coating_page.elements('a'))
    assert not (ROOT / 'products/strip-coat-poly-plate/index.html').exists()
    assert not any(a.get('href') == STRIP_COAT_ROUTE for doc in docs.values() for a in doc.elements('a'))
    assert all(STRIP_COAT_ID in category_products(landings[STRIP_COAT_ID])[b] for b in ['mtech', 'strip-plate'])
    boxes = [a for tag, a in overview_doc.tags if tag == 'article' and a.get('class') == 'brand-box']
    assert len(boxes) == len(DATA['brands'])
    assert 'data-brand-collapse' not in overview and 'class="brand-collapse"' not in overview
    conti_link = next(a for a in Document(overview).elements('a') if a.get('data-product-id') == 'conti-mbb-kba-genius')
    assert conti_link['href'] == CONTI_MBB_ROUTE and 'data-enquiry-id' not in conti_link
    panels = [a for tag, a in overview_doc.tags if a.get('class') == 'brand-panel']
    assert len(panels) == len(boxes) and all('hidden' in p and p.get('aria-hidden') == 'true' for p in panels)
    toggles = [a for a in overview_doc.elements('button') if 'data-brand-toggle' in a]
    assert len(toggles) == len(boxes)
    assert all(a.get('class') == 'brand-box-chevron' and a.get('aria-expanded') == 'false' for a in toggles)
    assert {a.get('aria-controls') for a in toggles} == {p['id'] for p in panels}
    for panel in re.findall(r'<div id="brand-panel-.*?</article>', overview, re.S):
        assert '<img' not in panel and 'brand-view-link' not in panel, 'Photo or View Brand returned to panel'
    assert {box['id'] for box in boxes} == {'browse-' + b['id'] for b in DATA['brands']}
    assert 'Explore Our Products by Brand' in overview and 'Browse by Brand' in overview
    assert '/assets/js/brand-browser.js' in overview
    for identity in ['mtech-active-sf', 'mtech-magnum-sf', 'mtech-wash-nw', 'mtech-fount-nw', 'mpack-underpacking', 'm3z-underpacking', 'sava-privilege', 'sava-privilege-uv-black']:
        assert f'data-product-id="{identity}"' in overview, f'Missing brand product: {identity}'
    assert 'category-catalogue' not in overview and 'Browse the full catalogue by category' not in overview
    names = [item['name'] for category in DATA['categories'] for item in category['items']]
    assert len(names) == len(set(names)), 'Duplicate portfolio product names'
    bars_name = 'Aluminium, Steel & Special Blanket Bars'
    bars = next(p for p in DATA['products'] if p['slug'] == 'blanket-bars')
    assert bars['name'] == lookup['blanket-bars'] == bars_name
    assert bars['manufacturer'] == 'b4p' and bars['image'] == 'Bar.png'
    assert bars['description'] == 'Aluminium, steel and special blanket bars for offset printing applications.'
    required = [bars_name, 'Calibrated Printing', 'Backing Printing', 'UV Printing', 'Crease Printing', 'Cold Foil Printing', 'House Set Printing', 'Business Forms', 'Die Punching Rule', 'Flatbed Plotter', 'Litho Perforation Rules', 'Cutting Sticks', 'Viskovita Sponge', 'Calibrated Underpacking Paper', 'Calibrated Underpacking Film', 'Pre-Spahn Sheets', 'ICP Paper', 'Anti-Marking Film', 'Underlay Blankets']
    assert set(required) <= set(names), 'Requested portfolio products missing'
    assert 'Security & Banknote Inks' not in overview and 'Vision & Inspection Systems' not in overview
    assert not (ROOT / 'contact/index.html').exists() and not (ROOT / 'partners/index.html').exists()
    for file, doc in docs.items():
        assert len(doc.elements('form')) == 1, f'Expected one shared contact form: {file}'
        form = doc.elements('form')[0]
        assert form.get('id') == 'contactForm' and form.get('name') == 'contact'
        assert form.get('method') == 'POST' and form.get('action') == 'https://formspree.io/f/xyejypyk'
        assert 'data-netlify' not in form and 'data-netlify-honeypot' not in form
        source = file.read_text(encoding='utf-8')
        assert '/assets/js/contact-form.js' in source
        assert 'id="contactFormStatus"' in source
        inputs = {a.get('name'): a for a in doc.elements('input')}
        assert {'name', 'email', 'company', 'product', '_gotcha'} <= inputs.keys()
        assert not {'form-name', 'bot-field'} & inputs.keys()
        assert inputs['email'].get('type') == 'email'
        assert any(a.get('name') == 'message' for a in doc.elements('textarea'))
        assert 'id="site-footer"' in source and 'Connect with us' in source
        assert 'https://wa.me/919619888755' in source and 'tel:+919619888755' in source and 'tel:+919930070755' in source
        assert 'mailto:info@chemo.in' in source
        assert '/assets/img/Chemo%20Map.png' in source
        assert 'Visit us in Mumbai' not in source
        assert len(doc.elements('iframe')) == 1, 'Shared footer map missing'
        qr = next(a for a in doc.elements('a') if a.get('class') == 'office-qr')
        assert 'cid=8531882542605945537' in qr['href'] and qr.get('target') == '_blank'
        assert 'nav-cta' not in source
        assert 'class="enquiry-band"' not in source and 'MAKE AN ENQUIRY' not in source.upper()
        assert 'productMenu' not in source and 'product-menu' not in source
        assert 'id="aboutMenu"' not in source and 'href="/about/team"' not in source
        assert '>Know Us</a>' in source and '>About Us</a>' not in source

        for link in doc.elements('a'):
            assert urlsplit(link.get('href', '')).path not in ['/partners', '/contact'], 'Removed page still linked'
    story = (ROOT / 'site/content/journey.html').read_text(encoding='utf-8')
    about = (ROOT / 'about/index.html').read_text(encoding='utf-8')
    for paragraph in re.findall(r'<p>.*?</p>', story, re.S):
        assert paragraph in about and paragraph not in home, 'Story not correctly moved to About'
    assert 'id="team"' in about and 'class="team-preview"' not in about
    team = about
    legacy_team = (ROOT / 'about/team/index.html').read_text(encoding='utf-8')
    assert "location.replace('/about/#team')" in legacy_team and 'teamDirectory' not in legacy_team
    assert 'id="teamDirectory"' in team and 'data-source="/site/data/team.json"' in team
    assert '/assets/js/team.js' in team and 'class="team-card"' not in team
    assert len({m['id'] for m in TEAM}) == len(TEAM), 'Duplicate team IDs'
    for member in TEAM:
        assert isinstance(member.get('enabled'), bool)
        if member.get('photo') and resolve(member['photo']).is_file():
            check_image_path(member['photo'])
    for name in ['Kirit Dwarkadas Bhuta', 'Vivek Bhuta']:
        assert name in about, 'Historical leadership content changed'
    for category in DATA['categories']:
        brand_ids = [b['brand'] for b in category['brands']]
        assert len(brand_ids) == len(set(brand_ids)), 'Duplicate category manufacturer'
        if category['id'] == 'printing-blankets':
            assert {'image', 'b4p'} <= set(brand_ids)
            assert brand_ids[:3] == ['image', 'mtech', 'continental']
        elif category['id'] == 'security-papers-substrates':
            assert 'image' in brand_ids and not {'macstar', 'b4p'} & set(brand_ids)
    assert DATA['categories'][1]['name'] == 'Offset Printing Blankets & Accessories'
    image_page = (ROOT / 'brands/image/index.html').read_text(encoding='utf-8')
    assert not (ROOT / 'image-brand.html').exists() and not (ROOT / 'image-brand').exists()
    assert image_page.count('class="image-family"') == 3
    assert image_page.count('class="image-product-card"') == 12
    assert image_page.count('class="image-product-brand"') == 12
    assert 'View in main catalogue' not in image_page
    assert 'Creasing Matrix &amp; Accessories</h2>' in image_page
    assert all(f'<h3>{name}</h3>' in image_page for name in [
        'PVC Base Medium Run Creasing Matrix', 'LONG RUN Presspan Base', 'Extra Long Run Fiber Base'])
    assert '<h3>Ejection Rubber</h3>' in image_page
    assert 'Roller Maintenance Products' in home and 'id="roller-maintenance-products"' in overview
    assert re.findall(r'<h3>(.*?)</h3>', image_page) == [
        'Sunrise', 'Print Master Blue', 'Print Master Green', 'Web Master Green', 'Underlay Blankets',
        'PVC Base Medium Run Creasing Matrix', 'LONG RUN Presspan Base', 'Extra Long Run Fiber Base',
        'Ejection Rubber', 'PX 100', 'PX 200', 'PX 300']
    assert lookup['image-image-sunrise'] == 'Image Sunrise'
    assert lookup['image-image-print-master-blue'] == 'Image Print Master Blue'
    for grade in ('100', '200', '300'):
        identity = 'image-px-' + grade
        assert lookup[identity] == 'PX ' + grade
        assert image_page.count(f'data-enquiry-id="{identity}"') == 1
    for name in ['Cutting Rules', 'Creasing Rules', 'Flatbed Plotter']:
        assert name not in re.sub(r'<script id="productEnquiryData".*?</script>', '', image_page, flags=re.S)
    die_category = next(c for c in DATA['categories'] if c['id'] == 'die-making-die-cutting-consumables')
    assert 'image' not in [b['brand'] for b in die_category['brands']]
    items = {i['name']: i for i in die_category['items']}
    assert items['Cutting Rules']['manufacturer']['brand'] == 'sigma'
    assert items['Creasing Rules']['manufacturer']['brand'] == 'sigma'
    assert items['Flatbed Plotter']['manufacturer']['brand'] == 'macstar'
    assert items['Die-Cutting Rules']['manufacturer']['brand'] == 'sigma'
    expected_brand_products = {
        'sigma': ['Creasing Rules', 'Cutting Rules'],
        'macstar': ['A Series', 'G Series'],
        'b4p': ['Autowash Cloth (Dry/Wet)', escape(bars_name), 'Cutting Sticks', 'Ink Duct Foil', 'Protective Foil', 'Tesamol Tape']}
    for brand_id, expected in expected_brand_products.items():
        source = (ROOT / f'brands/{brand_id}/index.html').read_text(encoding='utf-8')
        assert not (ROOT / f'{brand_id}-brand.html').exists() and not (ROOT / f'{brand_id}-brand').exists()
        assert source.count('class="image-product-card"') == len(expected)
        assert re.findall(r'<h3>(.*?)</h3>', source) == expected
        assert len(set(expected)) == len(expected)
        assert f'{DATA["site_url"]}/brands/{brand_id}' in source
        assert f'/brands/{brand_id}' in home
        assert '<h1><img src="' in source and '>Logo</h1>' not in source
    for portfolio in DATA['brand_portfolios']:
        for family in portfolio['families']:
            for record in family['products']:
                if not record.get('category_item'):
                    continue
                category = next(c for c in DATA['categories'] if c['id'] == record.get('category', family['category']))
                item = next(i for i in category['items'] if i['name'] == record['category_item'])
                assert item['manufacturer']['brand'] == portfolio['brand']
    expected_photos = {
        'image': {'Sunrise': 'Image/Sunrise.png', 'Print Master Blue': 'Image/PMBL.png',
                  'Print Master Green': 'Image/PMGR.png', 'Web Master Green': 'Image/WBGR.png',
                  'Underlay Blankets': 'Image/Underlay.png',
                  'PVC Base Medium Run Creasing Matrix': 'Image/creasing matrix.jpeg',
                  'LONG RUN Presspan Base': 'Image/creasing matrix.jpeg',
                  'Extra Long Run Fiber Base': 'Image/creasing matrix.jpeg',
                  'PX 100': 'Image/PX100.png', 'PX 200': 'Image/PX200.png',
                  'PX 300': 'Image/PX300.png', 'Ejection Rubber': 'Image/Ejection Rubber.png'},
        'sigma': {'Creasing Rules': 'Sigma/creasing rules.png', 'Cutting Rules': 'Sigma/Cutting rule.png'},
        'macstar': {'A Series': 'Macstar/Plotter A.png', 'G Series': 'Macstar/Plotter G.png'},
        'b4p': {bars_name: 'Bar.png', 'Tesamol Tape': 'B4p/Tessamol.png', 'Ink Duct Foil': 'B4p/Ink Duct Foil.png',
                'Protective Foil': 'B4p/Protective Foil.png'}}
    for brand_id, mappings in expected_photos.items():
        brand_doc = docs[ROOT / f'brands/{brand_id}/index.html']
        for name, path in mappings.items():
            photo = next(i for i in brand_doc.elements('img') if i.get('alt') == name)
            assert unquote(photo['src']) == '/assets/img/' + path, f'Incorrect product photo: {name}'
    ink = next(i for c in DATA['categories'] for i in c['items'] if i['name'] == 'Ink Duct Foil')
    assert ink['manufacturer']['brand'] == 'b4p' and ink.get('show_in_portfolio', True)
    protective = [i for c in DATA['categories'] for i in c['items'] if i['name'] == 'Protective Foil']
    assert len(protective) == 1 and protective[0]['manufacturer']['brand'] == 'b4p'
    foil_rows = re.search(r'id="brand-panel-b4p".*?</article>', overview, re.S)[0]
    foil_ids = [a.get('data-enquiry-id') for a in Document(foil_rows).elements('a')]
    assert foil_ids[foil_ids.index('ink-duct-foil') + 1] == 'protective-foil'
    assert (ROOT / 'assets/img/B4p/Ink Duct Foil.png').is_file(), 'Original Ink Duct Foil asset removed'
    assert 'Die-Cutting Rules</h3>' not in (ROOT / 'brands/sigma/index.html').read_text(encoding='utf-8')
    flatbed = (ROOT / 'products/flatbed-plotter/index.html').read_text(encoding='utf-8')
    assert 'class="category-manufacturer" href="/brands/macstar/"' in flatbed
    assert next(p for p in DATA['products'] if p['slug'] == 'flatbed-plotter')['manufacturer'] == 'macstar'
    brands = {b['id']: b for b in DATA['brands']}
    assert brands['marks-3zet']['url'] == '/brands/m3z/'
    m3z = (ROOT / 'brands/m3z/index.html').read_text(encoding='utf-8')
    assert 'OUR MANUFACTURING PARTNERS' in m3z and 'M3Z is a German manufacturer' in m3z
    assert landings['underpacking']['title'] in m3z and 'M3Z Product Range' in m3z
    assert 'data-enquiry-id="m3z-underpacking"' in m3z
    assert lookup['m3z-underpacking'] == 'M3Z Calibrated Underpacking Paper'
    assert 'Available Thicknesses</h4>' in m3z
    assert re.findall(r'<li>(\d+) µm</li>', m3z) == ['100', '150', '200', '250', '300', '350', '400', '500']
    macstar = resolve('/brands/macstar/').read_text(encoding='utf-8')
    assert 'Flatbed Plotters / Sample Makers</h2>' in macstar and 'Plotter Solutions' not in macstar
    brand_rows = [product for groups in brand_browser_data().values() for group in groups for product in group['products']]
    assert all(row['description'].strip() for row in brand_rows)
    assert len(re.findall(r'<small class="brand-product-description">[^<>]+</small>', overview)) == len(brand_rows)
    for brand_id, groups in brand_browser_data().items():
        panel = re.search(fr'id="brand-panel-{re.escape(brand_id)}".*?</article>', overview, re.S)[0]
        titles = re.findall(r'class="brand-category-toggle"[^>]*><span>([^<]+)</span>', panel)
        assert titles == [escape(group['name']) for group in groups]
    assert '/assets/img/M3z.png' in m3z and m3z.count('/assets/img/Underpacking.png') >= 2
    assert 'Product photograph to follow' not in m3z
    assert 'marks-3zet.de' not in (ROOT / 'site/data.json').read_text(encoding='utf-8')
    assert all('marks-3zet.de' not in file.read_text(encoding='utf-8') for file in pages)

    assert brands['eggen-chemicals']['name'] == 'Eggen - OEM Approved'
    assert brands['eggen-chemicals']['url'] == 'https://www.eggen.de/sheetfed-offset.html'
    assert brands['policrom']['url'] == 'https://policrom.it/en/products/calibrated-pet/'
    assert 'calibrated-underlay-sheets.html' not in overview and 'calibrated-underlay-sheets.html' not in home
    assert brands['macstar']['image'] == '/assets/img/Macstar.png'
    assert brands['ormag']['image'] == '/assets/img/ORMAG_LOGO.png'
    assert brands['ormag']['url'] == 'https://www.ormag-spa.it/home-eng'
    brochure = next(a for a in Document(overview).elements('a') if a.get('class') == 'btn btn-gold brochure-link')
    assert brochure['href'] == '/assets/img/CGI%20Brochure%202023.pdf' and brochure['target'] == '_blank'
    assert resolve(brochure['href']).read_bytes().startswith(b'%PDF-')
    assert 'CLICK HERE TO VIEW OUR BROCHURE' in overview
    slideshow = next(a for _, a in Document(home).tags if 'data-slides' in a)
    slides = json.loads(slideshow['data-slides'])
    home_products = [p for p in DATA['products'] if p.get('show_on_homepage', True)]
    slide_ids = [s['id'] for s in slides]
    assert len(set(slide_ids)) == len(slide_ids), 'Repeated product identities'
    expected_ids = {p['slug'] for p in DATA['products']}
    expected_ids.update(i['id'] for c in DATA['categories'] for i in c['items'] if i.get('show_in_portfolio', True))
    expected_ids.update(g['id'] for c in DATA['categories'] for g in c.get('groups', []))
    expected_ids.update(r['id'] for p in DATA['brand_portfolios'] for f in p['families'] for r in f['products'])
    expected_photos = {p['slug'] for p in DATA['products'] if p.get('image')}
    brand_ids = {r['id'] for p in DATA['brand_portfolios'] for f in p['families'] for r in f['products']}
    expected_photos.update(i['id'] for c in DATA['categories'] for i in c['items']
                           if (i.get('show_in_portfolio', True) or i['id'] in brand_ids)
                           and i.get('image') and i.get('homepage_hero', True))
    expected_photos.update(g['id'] for c in DATA['categories'] for g in c.get('groups', []) if g.get('image'))
    expected_photos.update(r['id'] for p in DATA['brand_portfolios'] for f in p['families'] for r in f['products']
                           if r.get('image') and r.get('homepage_hero', True))
    assert set(slide_ids) == expected_photos - {'underpacking', 'pavan-superpack-underpacking',
                                               'calibrated-underpacking-paper', 'pre-spahn-sheets', 'icp-paper'}
    assert slide_ids[:7] == ['blankets', 'image-image-sunrise', 'image-image-print-master-blue',
                             'image-print-master-green', 'image-web-master-green', 'conti-mbb-kba-genius', 'strip-plate']
    bars_index = slide_ids.index('blanket-bars')
    assert slide_ids[7:bars_index] == [identity for identity in ['mpack-underpacking', 'm3z-underpacking']
                                     if identity in expected_photos]
    assert slide_ids[bars_index:bars_index + 3] == ['blanket-bars', 'polyester-sheets', 'chemicals']
    homepage_placements = set(DATA['homepage_product_ids'])
    assert [identity for identity in slide_ids if identity in homepage_placements] == [
        identity for identity in DATA['homepage_product_ids'] if identity != 'underpacking']
    for lead, variants in {
        'flatbed-plotter': ['plotter-a-series', 'plotter-g-series'],
        'die-punching-rule': ['cutting-rules', 'creasing-rules'],
    }.items():
        start = slide_ids.index(lead) + 1
        assert slide_ids[start:start + len(variants)] == variants
    assert all(not s['src'].endswith('product-placeholder.svg') for s in slides), 'Placeholder returned to homepage slideshow'
    slide_by_name = {s['name']: s for s in slides}
    assert slide_by_name['Print Master Green']['id'] != slide_by_name['Web Master Green']['id']
    assert slide_by_name['Print Master Green']['src'] == '/assets/img/Image/PMGR.png'
    assert slide_by_name['Web Master Green']['src'] == '/assets/img/Image/WBGR.png'
    assert slide_by_name['Strip Coat Poly Plate']['src'] == '/assets/img/Stripping%20Blanket.png'
    assert slide_by_name['Ejection Rubber']['src'] == '/assets/img/Image/Ejection%20Rubber.png'
    assert slide_by_name['Roller Maintenance Products']['src'] == '/assets/img/Roller%20maintainance%20products.png'
    assert {'image-ejection-rubber', 'roller-maintenance-products'} <= set(DATA['homepage_product_ids'])
    assert [p['slug'] for p in home_products].index('flatbed-plotter') + 1 == [p['slug'] for p in home_products].index('creasing-matrix')
    assert len({p['slug'] for p in DATA['products']}) == len(DATA['products'])
    overview_ids = {a.get('id') for _, a in Document(overview).tags}
    assert all(p['catalogue_anchor'] in overview_ids for p in DATA['products'])
    range_section = home.split('<section class="home-range">', 1)[1].split('</section>', 1)[0]
    range_markup = range_section.split('<div class="home-product-grid">', 1)[1]
    assert 'More product categories' not in home and 'moreCategoriesTitle' not in home
    anchors = {i['id']: i.get('anchor', i['id']) for c in DATA['categories'] for i in c['items']}
    anchors.update({p['slug']: p['catalogue_anchor'] for p in DATA['products']})
    assert [a['href'] for a in Document(range_markup).elements('a')] == [
        routes.get(identity) or PRODUCT_DETAIL_ROUTES.get(identity) or '/products/?productId=' + identity + '#contactForm'
        for identity in DATA['homepage_product_ids']]
    card_headings = re.findall(r'<h3>(.*?)</h3>', range_markup)
    for identity, heading in zip(DATA['homepage_product_ids'], card_headings, strict=True):
        if identity in landings:
            assert heading.startswith(escape(landings[identity]['title']) + ' ')
    tile_images = {i['alt']: unquote(i['src']) for i in Document(range_markup).elements('img')}
    assert tile_images['Die Punching Rule'] == '/assets/img/Sigma/Die Rules.png'
    assert tile_images['Strip Coat Poly Plate'] == '/assets/img/Stripping Blanket.png'
    assert tile_images['Polyester Sheets (Adhesive / Non-Adhesive)'] == '/assets/img/Popk.png'
    assert lookup['sponges'] == 'Viskovita Sponge' and lookup['litho-perf'] == 'Litho Perforation Rules'
    assert die_category['name'] == 'Die-Making & Die-Cutting Essentials'
    assert all(resolve(s['src']).is_file() for s in slides)
    local_images = {i['src'] for doc in docs.values() for i in doc.elements('img') if i.get('src', '').startswith('/')}
    local_images.update(s['src'] for s in slides)
    for portfolio in DATA['brand_portfolios']:
        brand_url = manufacturers[portfolio['brand']]
        brand_file = ROOT / brand_url.strip('/') / 'index.html'
        brand_doc = docs[brand_file]
        source = brand_file.read_text(encoding='utf-8')
        assert [a.get('content') for a in brand_doc.elements('meta') if a.get('property') == 'og:title'] == [
            f'{portfolio["name"]} - {range_title(portfolio["heading"])} | Chemo Graphic International']
        assert re.findall(r'<h2 id="family-[^"]+">([^<]+)</h2>', source) == [
            escape(range_title(family['name'])) for family in portfolio['families']
            if family.get('enabled', True) and family.get('published', True)]
        cards = re.findall(r'<div class="image-product-copy">.*?<h3>.*?</h3><p>([^<>]+)</p>',
                           source)
        assert len(cards) == sum(a.get('class') == 'image-product-card' for a in brand_doc.elements('article'))
        if portfolio.get('hero_placeholder'):
            assert not any('data-slides' in a for _, a in brand_doc.tags), 'Placeholder hero should not create a slideshow'
            continue
        settings = next(a for _, a in brand_doc.tags if 'data-slides' in a)
        brand_slides = json.loads(settings['data-slides'])
        products = [resolve_brand_product(portfolio, family, record)
                    for family in portfolio['families'] for record in family['products']]
        expected_slides = {p['image'] or p['id'] for p in products}
        assert len(brand_slides) == len(expected_slides) + bool(portfolio.get('hero_lead_product'))
        if portfolio['brand'] == 'sigma':
            assert [unquote(slide['src']) for slide in brand_slides] == [
                '/assets/img/Sigma/Die Rules.png', '/assets/img/Sigma/creasing rules.png',
                '/assets/img/Sigma/Cutting rule.png']
            assert any(img.get('src') == brand_slides[0]['src'] and 'is-active' in img.get('class', '').split()
                       for img in brand_doc.elements('img'))
        assert {s['id'] for s in brand_slides} <= expected_ids
        local_images.update(s['src'] for s in brand_slides)
    for path in local_images:
        check_image_path(path)
    assert 'hero-slideshow-toggle' not in home and 'Pause slideshow</button>' not in home
    assert all(c in home for c in ['hero-playback', 'Previous product image', 'Next product image'])
    for file, doc in docs.items():
        text = ' '.join(doc.text)
        assert not any(old in text for old in ['Proprietor / Chairman', 'M.D.', 'Vivek Kirit Bhuta'])
        footer = file.read_text(encoding='utf-8').split('<footer', 1)[1]
        assert 'Image Brand' not in footer and 'Sigma Brand' not in footer
        for img in doc.elements('img'):
            if 'Image%20Logo' in img.get('src', ''):
                assert '/brands/image' in file.read_text(encoding='utf-8')
    home_links = [a['href'] for a in Document(home).elements('a')]
    assert home.count('id="partners"') == 1
    assert all((canonical_route(b['url']) if b['url'].startswith('/brands/') else b['url']) in home_links
               for b in DATA['brands']), 'Homepage manufacturer missing'
    assert not (ROOT / 'assets/css/pages.css').exists() and not (ROOT / 'site/legacy').exists()
    redirects = (ROOT / '_redirects').read_text(encoding='utf-8').splitlines()
    sources = [rule.split()[0] for rule in redirects]
    coating_route = routes[STRIP_COAT_ID]
    assert all(f'/products/strip-plate{suffix} {coating_route} 301' in redirects for suffix in ['', '/', '/index.html'])
    assert all(f'/products/strip-coat-poly-plate{suffix} {coating_route} 301' in redirects
               for suffix in ['', '/', '/index.html'])
    for suffix in ['', '/', '/index.html']:
        assert f'/brands/continental{suffix} {continental_url} 301' in redirects
    for doc in docs.values():
        for link in doc.elements('a'):
            href = link.get('href', '')
            assert not href.startswith('/brands/continental')
            if 'continental-industry.com/' in href and '/sava' not in href:
                assert href == continental_url and link.get('target') == '_blank'
    assert len(sources) == len(set(sources))
    dynamic_sources = [source for source in sources if '*' in source or ':' in source]
    assert len(dynamic_sources) <= 100 and len(sources) - len(dynamic_sources) <= 2000
    assert not dynamic_sources or sources[-len(dynamic_sources):] == dynamic_sources
    assert all(rule.split()[1].split('#')[0].split('?')[0] not in sources for rule in redirects)
    sitemap = ElementTree.parse(ROOT / 'sitemap.xml')
    sitemap_urls = {entry.text for entry in sitemap.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
    assert DATA['site_url'] == 'https://cg-int.online'
    assert f'Sitemap: {DATA["site_url"]}/sitemap.xml' in (ROOT / 'robots.txt').read_text(encoding='utf-8')
    assert all(line.startswith(DATA['site_url'] + '/') for line in (ROOT / 'llms.txt').read_text(encoding='utf-8').splitlines()
               if line.startswith('https://'))
    for route in direct_routes:
        assert all(path not in sources for path in (route, route.rstrip('/'), route + 'index.html'))
    assert '/products.html /products/ 301' in redirects
    for product in DATA['products']:
        identity = product['slug']
        for prefix in ['/products/', '/']:
            if prefix == '/products/' and f'/products/{identity}/' in direct_routes:
                continue
            for suffix in ['', '/', '/index.html']:
                destination = CONTI_MBB_ROUTE if identity == CONTI_MBB_ID else f'/products/?productId={identity}#contactForm'
                assert f'{prefix}{identity}{suffix} {destination} 301' in redirects
        if f'/products/{identity}/' not in direct_routes:
            assert DATA['site_url'] + '/products/' + identity + '/' not in sitemap_urls

    for suffix in ['', '/', '/index.html']:
        assert f'/about/team{suffix} /about/#team 301' in redirects
    for brand in ['image', 'sigma', 'macstar', 'b4p']:
        for suffix in ['', '/', '.html', '/index.html']:
            assert f'/{brand}-brand{suffix} /brands/{brand}/ 301' in redirects
    canonicals = set()
    for file, doc in docs.items():
        path = '/' + file.relative_to(ROOT).as_posix()
        expected_url = DATA['site_url'] + canonical_route(path.removesuffix('index.html'))
        canonical = [a['href'] for a in doc.elements('link') if a.get('rel') == 'canonical']
        assert canonical == [expected_url]
        assert [a['content'] for a in doc.elements('meta') if a.get('property') == 'og:url'] == canonical
        if file.name != 'thank-you.html':
            canonicals.add(expected_url)
        styles = [a['href'] for a in doc.elements('link') if a.get('rel') == 'stylesheet' and a.get('href', '').startswith('/')]
        assert styles == ['/assets/css/style.css'], 'More than one local stylesheet returned'
        for image in doc.elements('img'):
            if 'srcset' in image:
                assert image.get('sizes') and int(image['width']) > 0 and int(image['height']) > 0
                for candidate in image['srcset'].split(', '):
                    assert resolve(candidate.split()[0]).is_file(), candidate
            if image.get('fetchpriority') == 'high':
                assert image.get('loading') != 'lazy'
    assert sitemap_urls == canonicals
    registered = tds_documents()
    category_details = {resolve(routes[identity]): landing['detail_product_id']
                        for identity, landing in landings.items() if 'detail_product_id' in landing}
    for file, doc in docs.items():
        actions = [a for a in doc.elements('a') if 'tds-action' in a.get('class', '').split() or 'data-tds-product' in a]
        displayed = set()
        for action in actions:
            identity = action['data-tds-product']
            document = registered[identity]
            assert action['aria-label'].startswith('View TDS')
            assert 'btn-gold' in action['class'].split()
            if 'url' in document:
                assert action['href'] == document['url']
            else:
                assert action['href'] == asset(document['file'])
                check_image_path(action['href'])
            assert action['type'] == document['fileType']
            assert action['target'] == '_blank' and 'download' not in action
            assert {'noopener', 'noreferrer'} <= set(action['rel'].split())
            assert not any(key.startswith('data-enquiry') for key in action)
            brand_url = manufacturers[document['brandId']]
            assert (file == resolve('/products/')
                    or (brand_url.startswith('/') and file == resolve(brand_url))
                    or (identity in PRODUCT_DETAIL_ROUTES and file == resolve(PRODUCT_DETAIL_ROUTES[identity]))
                    or category_details.get(file) == identity)
            displayed.add(identity)
        if file == resolve('/products/'):
            assert displayed == set(registered)
        if file in category_details:
            identity = category_details[file]
            assert displayed == ({identity} if identity in registered else set())
        for identity, route in PRODUCT_DETAIL_ROUTES.items():
            if file == resolve(route):
                assert displayed == ({identity} if identity in registered else set())
        if displayed and (file in category_details or file in {resolve(route) for route in PRODUCT_DETAIL_ROUTES.values()}):
            source = file.read_text(encoding='utf-8')
            assert source.index('Enquire About This Product') < source.index('class="product-detail-tds"')
    print(f'PASS: TDS registry and links ({len(registered)} product entries).')
    print(f'PASS: {len(pages)} HTML entrypoints, all local routes/assets, headings, metadata and external-link attributes.')
    print('PASS: shared product range, catalogue and story content, JSON team directory, homepage manufacturer links and shared Formspree contact forms.')


if __name__ == '__main__':
    check()
