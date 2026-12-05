"""Validate generated pages, local links/assets and preserved source content."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "site/data.json").read_text(encoding="utf-8"))
TEAM = json.loads((ROOT / 'site/data/team.json').read_text(encoding='utf-8'))['teamMembers']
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
    pages = [file for file in ROOT.rglob("*.html") if 'site' not in file.relative_to(ROOT).parts and '.git' not in file.parts]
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
    assert len(pages) == 9 + len(DATA['products']), 'Expected one HTML file per canonical page'
    home = (ROOT / 'index.html').read_text(encoding='utf-8')
    for product in DATA['products']:
        route = '/products/' + product['slug']
        visible_items = [i for c in DATA['categories'] for i in c['items'] if i.get('product_slug') == product['slug'] and i.get('show_in_portfolio', True)]
        association_urls = [i.get('url') or route for i in visible_items]
        if product.get('show_on_homepage', True):
            assert '/products/#' + product['catalogue_anchor'] in home, f'Product anchor missing from homepage: {route}'
        if visible_items:
            assert any(url in overview for url in association_urls), f'Product missing from overview: {route}'
        detail = (ROOT / route[1:] / 'index.html').read_text(encoding='utf-8')
        if product['catalogue']:
            category = next(c for c in DATA['categories'] if c['id'] == product['catalogue'])
            for item in category['items']:
                if item.get('show_in_portfolio', True):
                    assert item['name'] in ' '.join(normalized(detail)), f'Catalogue item missing: {item["name"]}'
    assert 'class="catalog-grid"' not in overview, 'Large product grid returned to portfolio'
    assert overview.count('class="cat-block portfolio-category"') == 4
    names = [item['name'] for category in DATA['categories'] for item in category['items']]
    assert len(names) == len(set(names)), 'Duplicate portfolio product names'
    required = ['Blanket Bar', 'Calibrated Printing', 'Backing Printing', 'UV Printing', 'Crease Printing', 'Cold Foil Printing', 'House Set Printing', 'Business Forms', 'Die Punching Rule', 'Flatbed Plotter', 'Litho Perf', 'Cutting Sticks', 'Sponges', 'Calibrated Underpacking Paper', 'Calibrated Underpacking Film', 'Pre-Spahn Sheets', 'ICP Paper', 'Anti-Marking Film', 'Underlay Blankets']
    assert set(required) <= set(names), 'Requested portfolio products missing'
    assert 'Security & Banknote Inks' not in overview and 'Vision & Inspection Systems' not in overview
    assert not (ROOT / 'contact/index.html').exists() and not (ROOT / 'partners/index.html').exists()
    for file, doc in docs.items():
        assert len(doc.elements('form')) == 1, f'Expected one shared contact form: {file}'
        form = doc.elements('form')[0]
        assert form.get('data-netlify') == 'true' and form.get('name') == 'contact'
        assert form.get('method') == 'POST' and form.get('action') == '/thank-you.html'
        source = file.read_text(encoding='utf-8')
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
        assert 'id="aboutMenu"' in source and 'href="/#partners" class="nav-link' not in source

        for link in doc.elements('a'):
            assert urlsplit(link.get('href', '')).path not in ['/partners', '/contact'], 'Removed page still linked'
    story = (ROOT / 'site/content/journey.html').read_text(encoding='utf-8')
    about = (ROOT / 'about/index.html').read_text(encoding='utf-8')
    for paragraph in re.findall(r'<p>.*?</p>', story, re.S):
        assert paragraph in about and paragraph not in home, 'Story not correctly moved to About'
    assert '/about/team' in about and 'class="team-preview"' in about
    team = (ROOT / 'about/team/index.html').read_text(encoding='utf-8')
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
    assert image_page.count('class="image-product-card"') == 7
    assert image_page.count('class="image-product-brand"') == 7
    assert 'View in main catalogue' not in image_page
    for name in ['Image Sunrise', 'Image Print Master Blue', 'Print Master Green', 'Web Master Green',
                 'Underlay Blankets', 'Creasing Matrix', 'Anti Set-Off Spray Powder']:
        assert name in image_page
    for name in ['Cutting Rules', 'Creasing Rules', 'Flatbed Plotter']:
        assert name not in image_page
    die_category = next(c for c in DATA['categories'] if c['id'] == 'die-making-die-cutting-consumables')
    assert 'image' not in [b['brand'] for b in die_category['brands']]
    items = {i['name']: i for i in die_category['items']}
    assert items['Cutting Rules']['manufacturer']['brand'] == 'sigma'
    assert items['Creasing Rules']['manufacturer']['brand'] == 'sigma'
    assert items['Flatbed Plotter']['manufacturer']['brand'] == 'macstar'
    assert items['Die-Cutting Rules']['manufacturer']['brand'] == 'sigma'
    expected_brand_products = {
        'sigma': ['Creasing Rules', 'Cutting Rules'],
        'macstar': ['Plotter A Series', 'Plotter G Series'],
        'b4p': ['Autowash Cloth (Dry/Wet)', 'Blanket Bars', 'Cutting Sticks', 'Tesamol Tape', 'Ink Duct Foil']}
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
        'image': {'Image Sunrise': 'Image/Sunrise.png', 'Image Print Master Blue': 'Image/PMBL.png',
                  'Print Master Green': 'Image/PMGR.png', 'Web Master Green': 'Image/PMGR.png',
                  'Underlay Blankets': 'Image/Underlay.png', 'Creasing Matrix': 'Image/creasing matrix.jpeg',
                  'Anti Set-Off Spray Powder': 'Image/Anti Setoff.png'},
        'sigma': {'Creasing Rules': 'Sigma/creasing rules.png', 'Cutting Rules': 'Sigma/Cutting rule.png'},
        'macstar': {'Plotter A Series': 'Macstar/Plotter A.png', 'Plotter G Series': 'Macstar/Plotter G.png'},
        'b4p': {'Tesamol Tape': 'B4p/Tessamol.png', 'Ink Duct Foil': 'B4p/Ink Duct Foil.png'}}
    for brand_id, mappings in expected_photos.items():
        brand_doc = docs[ROOT / f'brands/{brand_id}/index.html']
        for name, path in mappings.items():
            photo = next(i for i in brand_doc.elements('img') if i.get('alt') == name)
            assert unquote(photo['src']) == '/assets/img/' + path, f'Incorrect product photo: {name}'
    ink = next(i for c in DATA['categories'] for i in c['items'] if i['name'] == 'Ink Duct Foil')
    assert ink['manufacturer']['brand'] == 'b4p' and ink.get('show_in_portfolio', True)
    assert not any(i['name'] == 'Protective Foil' for c in DATA['categories'] for i in c['items'])
    assert 'Protective Foil' not in (ROOT / 'brands/b4p/index.html').read_text(encoding='utf-8')
    assert (ROOT / 'assets/img/B4p/Ink Duct Foil.png').is_file(), 'Original Ink Duct Foil asset removed'
    assert 'Die-Cutting Rules</h3>' not in (ROOT / 'brands/sigma/index.html').read_text(encoding='utf-8')
    flatbed = (ROOT / 'products/flatbed-plotter/index.html').read_text(encoding='utf-8')
    assert 'Macstar' in flatbed and 'Image product range' not in flatbed
    brands = {b['id']: b for b in DATA['brands']}
    assert brands['macstar']['image'] == '/assets/img/Macstar.png'
    assert brands['ormag']['image'] == '/assets/img/ORMAG_LOGO.avif'
    assert brands['ormag']['url'] == 'https://www.ormag-spa.it/home-eng'
    brochure = next(a for a in Document(overview).elements('a') if a.get('class') == 'btn btn-gold brochure-link')
    assert brochure['href'] == '/assets/img/CGI%20Brochure%202023.pdf' and brochure['target'] == '_blank'
    assert resolve(brochure['href']).read_bytes().startswith(b'%PDF-')
    assert 'CLICK HERE TO VIEW OUR BROCHURE' in overview
    slideshow = next(a for _, a in Document(home).tags if 'data-slides' in a)
    slides = json.loads(slideshow['data-slides'])
    home_products = [p for p in DATA['products'] if p.get('show_on_homepage', True)]
    assert [s['name'] for s in slides] == [p['name'] for p in home_products]
    assert len(slides) == len(home_products), 'Homepage slideshow must match the Product Range exactly'
    from urllib.parse import quote
    assert [s['src'] for s in slides] == [quote('/assets/img/' + p['image'], safe='/') for p in home_products]
    assert len({p['slug'] for p in DATA['products']}) == len(DATA['products'])
    overview_ids = {a.get('id') for _, a in Document(overview).tags}
    assert all(p['catalogue_anchor'] in overview_ids for p in DATA['products'])
    range_markup = home.split('<div class="home-product-grid">', 1)[1].split('</section>', 1)[0]
    assert [a['href'] for a in Document(range_markup).elements('a')] == ['/products/#' + p['catalogue_anchor'] for p in home_products]
    assert die_category['name'] == 'Die-Making & Die-Cutting Essentials'
    assert all(resolve(s['src']).is_file() for s in slides)
    local_images = {i['src'] for doc in docs.values() for i in doc.elements('img') if i.get('src', '').startswith('/')}
    local_images.update(s['src'] for s in slides)
    for portfolio in DATA['brand_portfolios']:
        brand_doc = docs[ROOT / f'brands/{portfolio["brand"]}/index.html']
        settings = next(a for _, a in brand_doc.tags if 'data-slides' in a)
        brand_slides = json.loads(settings['data-slides'])
        assert len(brand_slides) == sum(len(f['products']) for f in portfolio['families'])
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
    assert all(b['url'] in home_links for b in DATA['brands']), 'Homepage manufacturer missing'
    assert not (ROOT / 'assets/css/pages.css').exists() and not (ROOT / 'site/legacy').exists()
    redirects = (ROOT / '_redirects').read_text(encoding='utf-8').splitlines()
    assert '/products.html /products 301' in redirects
    for brand in ['image', 'sigma', 'macstar', 'b4p']:
        for suffix in ['', '/', '.html', '/index.html']:
            assert f'/{brand}-brand{suffix} /brands/{brand} 301' in redirects
    for doc in docs.values():
        styles = [a['href'] for a in doc.elements('link') if a.get('rel') == 'stylesheet' and a.get('href', '').startswith('/')]
        assert styles == ['/assets/css/style.css'], 'More than one local stylesheet returned'
    print(f'PASS: {len(pages)} HTML entrypoints, all local routes/assets, headings, metadata and external-link attributes.')
    print('PASS: shared product range, catalogue and story content, JSON team directory, homepage manufacturer links and shared Netlify contact forms.')


if __name__ == '__main__':
    check()
