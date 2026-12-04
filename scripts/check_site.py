"""Validate generated pages, local links/assets and preserved source content."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "site/data.json").read_text(encoding="utf-8"))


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

    assert (ROOT / 'products.html').read_bytes() == (ROOT / 'products/index.html').read_bytes()
    overview = (ROOT / 'products.html').read_text(encoding='utf-8')
    home = (ROOT / 'index.html').read_text(encoding='utf-8')
    for product in DATA['products']:
        route = '/products/' + product['slug']
        association_urls = [i.get('url') for c in DATA['categories'] for i in c['items'] if i.get('product_slug') == product['slug'] and i.get('url')]
        assert route in home and (route in overview or any(url in overview for url in association_urls)), f'Product missing from overview: {route}'
        detail = (ROOT / route[1:] / 'index.html').read_text(encoding='utf-8')
        if product['catalogue']:
            category = next(c for c in DATA['categories'] if c['id'] == product['catalogue'])
            for item in category['items']:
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
    assert team.count('class="team-card"') == 2
    for member in DATA['team']:
        assert member['name'] in team and member['designation'] in team
        assert member['name'] in about and member['designation'] in about
    assert [(m['name'], m['designation']) for m in DATA['team']] == [
        ('Kirit Dwarkadas Bhuta', 'Founder | President | Designated Partner'),
        ('Vivek Bhuta', 'Business Head | Designated Partner')]
    for category in DATA['categories']:
        brand_ids = [b['brand'] for b in category['brands']]
        assert len(brand_ids) == len(set(brand_ids)), 'Duplicate category manufacturer'
        if category['id'] in ['printing-blankets', 'security-papers-substrates']:
            assert {'image', 'b4p'} <= set(brand_ids)
    assert DATA['categories'][1]['name'] == 'Offset Printing Blankets & Accessories'
    image_page = (ROOT / 'brands/image/index.html').read_text(encoding='utf-8')
    assert image_page == (ROOT / 'image-brand.html').read_text(encoding='utf-8')
    assert image_page == (ROOT / 'image-brand/index.html').read_text(encoding='utf-8')
    assert image_page.count('class="image-family"') == 2
    assert image_page.count('class="image-product-card"') == 6
    assert image_page.count('class="image-product-brand"') == 6
    assert 'View in main catalogue' not in image_page
    for name in ['Image Sunrise', 'Image Print Master Blue', 'Print Master Green', 'Web Master Green',
                 'Underlay Blankets', 'Anti Set-Off Spray Powder']:
        assert name in image_page
    for name in ['Creasing Matrix', 'Cutting Rules', 'Creasing Rules', 'Flatbed Plotter']:
        assert name not in image_page
    die_category = next(c for c in DATA['categories'] if c['id'] == 'die-making-die-cutting-consumables')
    assert 'image' not in [b['brand'] for b in die_category['brands']]
    items = {i['name']: i for i in die_category['items']}
    assert items['Cutting Rules']['manufacturer']['brand'] == 'sigma'
    assert items['Creasing Rules']['manufacturer']['brand'] == 'sigma'
    assert items['Flatbed Plotter']['manufacturer']['brand'] == 'macstar'
    assert items['Die-Cutting Rules']['manufacturer']['brand'] == 'sigma'
    expected_brand_products = {
        'sigma': ['Die-Cutting Rules', 'Creasing Rules', 'Cutting Rules'],
        'macstar': ['Plotter A Series', 'Plotter G Series'],
        'b4p': ['Autowash Cloth (Dry/Wet)', 'Blanket Bars', 'Cutting Sticks', 'Ink Duct Foil', 'Tesamol Tape', 'Protective Foil']}
    for brand_id, expected in expected_brand_products.items():
        source = (ROOT / f'brands/{brand_id}/index.html').read_text(encoding='utf-8')
        assert source == (ROOT / f'{brand_id}-brand.html').read_text(encoding='utf-8')
        assert source == (ROOT / f'{brand_id}-brand/index.html').read_text(encoding='utf-8')
        assert source.count('class="image-product-card"') == len(expected)
        assert re.findall(r'<h3>(.*?)</h3>', source) == expected
        assert len(set(expected)) == len(expected)
        assert f'{DATA["site_url"]}/brands/{brand_id}' in source
        assert f'/brands/{brand_id}' in home
    for portfolio in DATA['brand_portfolios']:
        for family in portfolio['families']:
            for record in family['products']:
                if not record.get('category_item'):
                    continue
                category = next(c for c in DATA['categories'] if c['id'] == record.get('category', family['category']))
                item = next(i for i in category['items'] if i['name'] == record['category_item'])
                assert item['manufacturer']['brand'] == portfolio['brand']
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
    assert [s['name'] for s in slides] == [p['name'] for p in DATA['products']]
    assert all(resolve(s['src']).is_file() for s in slides)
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
    print(f'PASS: {len(pages)} HTML entrypoints, all local routes/assets, headings, metadata and external-link attributes.')
    print('PASS: eleven products, original catalogue and story content, two correct team profiles, homepage manufacturer links and shared Netlify contact forms.')


if __name__ == '__main__':
    check()
