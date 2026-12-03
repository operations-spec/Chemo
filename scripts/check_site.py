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
        assert route in home and route in overview, f'Product missing from overview: {route}'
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
    home_links = [a['href'] for a in Document(home).elements('a')]
    assert home.count('id="partners"') == 1
    assert all(b['url'] in home_links for b in DATA['brands']), 'Homepage manufacturer missing'
    print(f'PASS: {len(pages)} HTML entrypoints, all local routes/assets, headings, metadata and external-link attributes.')
    print('PASS: eleven products, original catalogue and story content, two correct team profiles, homepage manufacturer links and shared Netlify contact forms.')


if __name__ == '__main__':
    check()
