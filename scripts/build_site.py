"""Build the existing static website using shared partials and catalogue data.

Run: python scripts/build_site.py. No third-party packages are required.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from html import escape, unescape
from urllib.parse import quote, unquote, urlsplit
import json
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "site"
DATA = json.loads((SOURCE / "data.json").read_text(encoding="utf-8"))
IMAGE_VARIANTS = json.loads((SOURCE / 'image-variants.json').read_text(encoding='utf-8'))
HERO_SIZES = '(max-width: 767px) calc(100vw - 40px), (max-width: 1340px) 48vw, 630px'
PRODUCTS = DATA["products"]
BRANDS = {brand['id']: brand for brand in DATA['brands']}
CATEGORIES = DATA['categories']
CATEGORY_LANDINGS = DATA['category_landings']
CONTI_MBB_ID = 'conti-mbb-kba-genius'
CONTI_MBB_ROUTE = f'/products/{CONTI_MBB_ID}/'
STRIP_COAT_ID = 'strip-plate'
STRIP_COAT_ROUTE = '/products/strip-coat-poly-plate/'
PRODUCT_DETAIL_ROUTES = {CONTI_MBB_ID: CONTI_MBB_ROUTE, STRIP_COAT_ID: STRIP_COAT_ROUTE}
TDS_BRANDS = {'image', 'b4p'}
TDS_PARTNER_PRODUCTS = {
    'plotter-a-series': 'macstar',
    'plotter-g-series': 'macstar',
    'cutting-rules': 'sigma',
    'creasing-rules': 'sigma',
    'm3z-underpacking': 'marks-3zet',
    STRIP_COAT_ID: 'mtech',
    CONTI_MBB_ID: 'continental',
}
for category in CATEGORIES:
    for item in category['items']:
        if 'name' not in item:
            item['name'] = next(p['name'] for p in PRODUCTS if p['slug'] == item['product_slug'])
PAGES = []


def read(path):
    return (SOURCE / path).read_text(encoding="utf-8")


def asset(path):
    return quote(path, safe="/")


@lru_cache(maxsize=None)
def image_variant(path):
    record = IMAGE_VARIANTS.get(path)
    if record:
        source = ROOT / path.lstrip('/')
        if source.is_file() and sha256(source.read_bytes()).hexdigest() == record.get('source_sha256'):
            return {key: record[key] for key in ('width', 'height', 'srcset')}
    return {}


def responsive_image(match):
    tag = match.group()
    src = re.search(r'\bsrc="([^"]+)"', tag)
    record = image_variant(unquote(unescape(src[1]))) if src else {}
    if not record:
        return tag
    attrs = ''
    if ' width=' not in tag:
        attrs += f' width="{record["width"]}" height="{record["height"]}"'
    if record['srcset']:
        if 'fetchpriority="high"' in tag:
            sizes = HERO_SIZES
        elif 'width="180" height="150"' in tag:
            sizes = '180px'
        else:
            sizes = 'auto, (max-width: 767px) calc(100vw - 40px), 440px'
        attrs += f' srcset="{record["srcset"]}" sizes="{sizes}"'
    if 'decoding=' not in tag:
        attrs += ' decoding="async"'
    return tag[:src.end()] + attrs + tag[src.end():]


def runtime_images(prefix, extra=()):
    return escape(json.dumps({path: image_variant(path) for path in IMAGE_VARIANTS
                              if (path.startswith(prefix) or path in extra) and image_variant(path)},
                             separators=(',', ':')), quote=True)


def arrow():
    return '<span aria-hidden="true">&rarr;</span>'


def enquiry_url(identity):
    return '/products/?productId=' + quote(identity, safe='') + '#contactForm'


def enquiry_attributes(identity):
    return f'href="{escape(enquiry_url(identity), quote=True)}" data-enquiry-id="{escape(identity, quote=True)}"'


def range_enquiry_attributes(context):
    return f'href="?range={quote(context, safe="")}#contactForm" data-enquiry-range="{escape(context, quote=True)}"'


def category_url(landing):
    return f'/products/{landing["slug"]}/'


def range_title(value):
    """Resolve catalogue category references and retain labels for mixed brand ranges."""
    return ' & '.join(CATEGORY_LANDINGS[key]['title'] for key in value) if isinstance(value, list) else value


def product_link_attributes(identity):
    if identity in PRODUCT_DETAIL_ROUTES:
        return f'href="{PRODUCT_DETAIL_ROUTES[identity]}"'
    return enquiry_attributes(identity)


def product_enquiry_data():
    # Derived output, never a second manually maintained product catalogue.
    products = {p['id']: p['name'] for p in consolidated_product_slides()}
    for groups in brand_browser_data().values():
        for group in groups:
            for product in group['products']:
                products.setdefault(product['id'], product['name'])
    return products


def product_enquiry_json():
    return json.dumps(product_enquiry_data(), ensure_ascii=True).replace('<', chr(92) + 'u003c')


@lru_cache(maxsize=1)
def tds_documents():
    registry = json.loads((SOURCE / 'data/tds.json').read_text(encoding='utf-8'))
    if registry.get('schemaVersion') != '1.0' or not isinstance(registry.get('documents'), list):
        raise ValueError('Invalid TDS registry schema')
    if not registry['documents']:
        return {}
    catalogue = product_enquiry_data()
    owners = {}
    for brand, groups in brand_browser_data().items():
        for group in groups:
            for product in group['products']:
                owners.setdefault(product['id'], set()).add(brand)
    documents = {}
    seen = set()
    for row in registry['documents']:
        identity, brand_id = row['productId'], row['brandId']
        if identity in seen:
            raise ValueError(f'Duplicate TDS product: {identity}')
        seen.add(identity)
        product_owners = owners.get(identity, set())
        eligible = product_owners <= TDS_BRANDS or TDS_PARTNER_PRODUCTS.get(identity) == brand_id
        if (identity not in catalogue or brand_id not in BRANDS or brand_id not in product_owners
                or not eligible):
            raise ValueError(f'TDS requires an eligible product and brand: {identity}, {brand_id}')
        if not isinstance(row.get('tdsAvailable'), bool) or not row.get('displayName', '').strip():
            raise ValueError(f'TDS requires a display name and boolean availability: {identity}')
        if 'url' in row:
            url = urlsplit(row['url'])
            if ('file' in row or url.scheme != 'https' or not url.hostname or url.username is not None
                    or row.get('fileType') not in {'text/html', 'application/pdf'}):
                raise ValueError(f'TDS requires an HTTPS URL and supported MIME type: {identity}')
        else:
            path = row.get('file', '')
            if (not re.fullmatch(r'/assets/[^?#%\\]+\.pdf', path, flags=re.IGNORECASE)
                    or set(path.split('/')[1:]) & {'', '.', '..'} or row.get('fileType') != 'application/pdf'):
                raise ValueError(f'TDS requires a local PDF asset and PDF MIME type: {identity}')
            source = ROOT / path.lstrip('/')
            if not source.resolve().is_relative_to((ROOT / 'assets').resolve()) or not source.is_file():
                raise ValueError(f'Missing or invalid TDS file: {path}')
            with source.open('rb') as pdf:
                if pdf.read(5) != b'%PDF-':
                    raise ValueError(f'Invalid PDF signature: {path}')
        if row['tdsAvailable']:
            documents[identity] = row
    return documents


def tds_action(identity, brand_id=None):
    document = tds_documents().get(identity)
    if not document or (brand_id is not None and document['brandId'] != brand_id):
        return ''
    label = escape(document['displayName'], quote=True)
    href = escape(document['url'], quote=True) if 'url' in document else asset(document['file'])
    return (f'<a class="btn btn-gold tds-action" href="{href}" target="_blank" '
            f'rel="noopener noreferrer" type="{document["fileType"]}" data-tds-product="{escape(identity, quote=True)}" '
            f'aria-label="View TDS — {label}">VIEW TDS</a>')


def navigation(active):
    links = []
    for key, label, url in [("home", "Home", "/"), ("about", "Know Us", "/about"),
                            ("products", "Products", "/products"),
                            ("contact", "Contact", "#site-footer")]:
        current = ' class="nav-link active" aria-current="page"' if key == active else ' class="nav-link"'
        link = f'<a href="{url}"{current}>{label}</a>'
        links.append(link)
    return '<nav class="main-nav" id="mainNav" aria-label="Main navigation">' + '\n'.join(links) + '</nav>'


def page(route, title, description, content, active):
    route = route.rstrip('/') or '/'
    header = read("partials/header.html").replace("{{navigation}}", navigation(active))
    canonical = DATA["site_url"] + canonical_route(route)
    footer = read('partials/footer.html').replace('{{contact_form}}', read('partials/contact-form.html'))
    html = f'''<!DOCTYPE html>
<!-- Generated by scripts/build_site.py; edit shared sources in site/. -->
<html lang="en">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{escape(title)} | Chemo Graphic International</title>
    <meta name="description" content="{escape(description, quote=True)}" />
    <link rel="canonical" href="{canonical}" />
    <meta property="og:title" content="{escape(title, quote=True)} | Chemo Graphic International" />
    <meta property="og:description" content="{escape(description, quote=True)}" />
    <meta property="og:url" content="{canonical}" />
    <meta property="og:type" content="website" />
    <link rel="icon" type="image/png" href="/assets/img/Chemo.png" />
    <link rel="preload" as="font" type="font/woff2" href="/assets/optimized/cormorant-garamond-latin-d80df8ff5aecd299.woff2" crossorigin />
    <script src="/assets/js/theme.js"></script>
    <link rel="stylesheet" href="/assets/css/style.css" />
</head>
<body id="top" class="multipage" data-page="{active}">
    <a class="skip-link" href="#main">Skip to content</a>
    {header}
    <main id="main">{content}</main>
    {footer}
    <a href="#top" class="back-to-top" id="backToTop" aria-label="Back to top"><i class="fa-solid fa-angle-up" aria-hidden="true"></i></a>
    <script id="productEnquiryData" type="application/json">{product_enquiry_json()}</script>
    <script defer src="/assets/js/main.js"></script>
    <script defer src="/assets/js/contact-form.js"></script>
{'<script defer src="/assets/js/team.js"></script>' if route == '/about' else ''}
{'<script defer src="/assets/js/brand-browser.js"></script>' if route == '/products' else ''}
</body>
</html>
'''
    html = re.sub(r'<img\b[^>]*>', responsive_image, html)
    html = re.sub(r'href="(/(?:about|products|brands/[a-z0-9-]+))(?=[#?"])', r'href="\1/', html)
    if route == "/":
        outputs = [ROOT / "index.html"]
    elif route == "/thank-you.html":
        outputs = [ROOT / "thank-you.html"]
    else:
        outputs = [ROOT / route[1:] / "index.html"]
    for output in outputs:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text('\n'.join(line.rstrip() for line in html.splitlines()) + '\n', encoding="utf-8")
    PAGES.append(route)


def canonical_route(route):
    if route.endswith('.html'):
        return route.removesuffix('.html')
    return route if route.endswith('/') else route + '/'


def intro(eyebrow, title, description, parent=None):
    crumb = '<a href="/">Home</a><span aria-hidden="true">/</span>'
    if parent:
        crumb += f'<a href="{parent[1]}">{parent[0]}</a><span aria-hidden="true">/</span>'
    return f'''<section class="page-intro"><div class="container">
        <nav class="breadcrumbs" aria-label="Breadcrumb">{crumb}<span aria-current="page">{escape(title)}</span></nav>
        <p class="section-eyebrow">{eyebrow}</p><h1>{escape(title)}</h1><p class="intro-description">{escape(description)}</p>
    </div></section>'''


def team_section():
    icons = {area.get('icon') for area in json.loads((SOURCE / 'data/team.json').read_text(
        encoding='utf-8-sig'))['supportAreas']}
    return f'''<section class="team-section" id="team" aria-labelledby="teamTitle"><div class="container">
        <p class="section-eyebrow">Our Team</p><h2 id="teamTitle">Meet Our Team</h2>
        <p id="teamStatus" role="status">Loading our team…</p>
        <div id="teamDirectory" class="team-directory" data-source="/site/data/team.json" data-images="{runtime_images('/public/images/about/', icons)}" aria-busy="true"></div>
        <noscript><p>Please enable JavaScript to view our team directory.</p></noscript></div></section>'''


def brand_visual(brand, image_class='partner-logo'):
    if brand['image']:
        return f'<img src="{asset(brand["image"])}" alt="{escape(brand["name"])} logo" class="{image_class}" loading="lazy" />'
    return f'<span class="brand-wordmark">{escape(brand["name"])}</span>'


def partner_cards():
    cards = []
    for brand in DATA['brands']:
        external = ' target="_blank" rel="noopener noreferrer"' if brand['url'].startswith('http') else ''
        cards.append(f'''<a href="{escape(brand['url'], quote=True)}" class="{brand['class']} partner-brand-{brand['id']}"{external} aria-label="{escape(brand['label'], quote=True)}">
            <span class="partner-logo-wrap partner-logo-wrap-light"><span class="partner-logo-stage">{brand_visual(brand, brand['logo_class'])}</span></span>
            <span class="partner-name">{escape(brand['name'])}</span></a>''')
    return ''.join(cards)


def portfolio_category(category, show_logos=True):
    logos = []
    for association in category['brands']:
        brand = BRANDS[association['brand']]
        url = association['url']
        external = ' target="_blank" rel="noopener noreferrer"' if url.startswith('http') else ''
        logos.append(f'<a href="{escape(url, quote=True)}" class="cat-brand-link"{external} aria-label="{escape(association["label"], quote=True)}">{brand_visual(brand)}</a>')
    items = []
    def item_link(item):
        if item.get('show_in_portfolio', True) is False:
            return ''
        name = escape(item['name'])
        attributes = enquiry_attributes(item['id'])
        bullet = '<i class="fa-solid fa-circle" aria-hidden="true"></i>'
        photo = ''
        if item.get('show_image'):
            product = next((p for p in PRODUCTS if p['slug'] == item.get('product_slug')), {})
            image = item.get('image') or product.get('image') or 'product-placeholder.svg'
            photo = f'<img class="cat-item-photo" src="{asset("/assets/img/" + image)}" alt="{name}" width="80" height="60" loading="lazy" />'
        ident = f' id="{item["anchor"]}" tabindex="0"' if item.get('anchor') else ''
        return f'<a {attributes} class="cat-item"{ident}>{bullet}{photo}<span>{name}</span></a>'
    items = [item_link(item) for item in category['items'] if not item.get('group')]
    groups = []
    for group in category.get('groups', []):
        contents = ''.join(item_link(item) for item in category['items'] if item.get('group') == group['id'])
        groups.append(f'''<section class="cat-product-group" id="{group['id']}" aria-labelledby="title-{group['id']}">
            <div class="cat-group-heading"><img src="{asset('/assets/img/' + (group.get('image') or 'product-placeholder.svg'))}" alt="{escape(group['name'])}" width="120" height="90" loading="lazy" /><h3 id="title-{group['id']}">{escape(group['name'])}</h3></div><div class="cat-items">{contents}</div></section>''')
    return f'''<section class="cat-block portfolio-category" id="{category['id']}" aria-labelledby="title-{category['id']}">
        <div class="cat-head"><div class="cat-title"><i class="{category['icon']}" aria-hidden="true"></i><h2 id="title-{category['id']}">{escape(category['name'])}</h2></div>
        {f'<div class="cat-brand-links" aria-label="{escape(category["name"])} manufacturers">{"".join(logos)}</div>' if show_logos else ''}</div>
        <div class="cat-items">{''.join(items)}</div>{''.join(groups)}</section>'''


def cards(products=PRODUCTS, compact=False):
    aliases = {"blankets": "printing-blankets", "underpacking": "security-papers-substrates", "chemicals": "press-room-chemistry", "die-punching-rule": "die-making-die-cutting-consumables"}
    output = []
    for product in products:
        p = product
        ident = f' id="{aliases[p["slug"]]}"' if not compact and p["slug"] in aliases else ''
        image = asset('/assets/img/' + (p.get('image') or 'product-placeholder.svg'))
        description = '' if compact else f'<p>{escape(p["description"])}</p><span class="catalog-link">View Product {arrow()}</span>'
        identity = p.get('id') or p['slug']
        landing = CATEGORY_LANDINGS.get(identity) if compact else None
        name = landing['title'] if landing else p['label'] if compact else p['name']
        link = f'href="{category_url(landing)}"' if landing else product_link_attributes(identity)
        output.append(f'''<article class="catalog-card"{ident}><a {link}>
            <div class="catalog-image"><img src="{image}" alt="{escape(p['name'])}" width="640" height="440" loading="lazy" /></div>
            <div class="catalog-copy"><h3>{escape(name)} {arrow() if compact else ''}</h3>{description}</div></a></article>''')
    return ''.join(output)


def slideshow(slides, visual_class, label):
    config = [{'id': p['id'] if 'id' in p else p['slug'], 'src': asset('/assets/img/' + (p.get('image') or 'product-placeholder.svg')), 'name': p['name']} for p in slides]
    for slide in config:
        srcset = image_variant(unquote(slide['src'])).get('srcset')
        if srcset:
            slide['srcset'] = srcset
    return f'''<div class="{visual_class} hero-slideshow" data-slides="{escape(json.dumps(config, separators=(',', ':')), quote=True)}" data-slide-sizes="{HERO_SIZES}" role="region" aria-label="{escape(label)}">
        <div class="hero-slides-frame"><img class="hero-slide is-active" src="{config[0]['src']}" alt="{escape(config[0]['name'])}" width="800" height="640" fetchpriority="high" />
        <button class="hero-playback" type="button" aria-label="Pause product slideshow" aria-pressed="false"></button>
        <div class="hero-slide-controls" role="group" aria-label="Slideshow navigation">
        <button class="hero-slide-arrow hero-slide-previous" type="button" aria-label="Previous product image"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m14 6-6 6 6 6" /></svg></button>
        <button class="hero-slide-arrow hero-slide-next" type="button" aria-label="Next product image"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m10 6 6 6-6 6" /></svg></button></div></div>
        <span class="hero-slide-caption">{escape(config[0]['name'])}</span></div>'''


def home():
    image = DATA['hero_image'] or DATA['hero_placeholder']
    alt = DATA['hero_image_alt'] if DATA['hero_image'] else 'Abstract champagne-gold panels; hero photograph placeholder'
    slides = homepage_slides()
    if slides and not DATA['hero_image']:
        visual = slideshow(slides, 'mp-hero-visual', 'Our product photographs')
    else:
        visual = f'<div class="mp-hero-visual"><img src="{asset(image)}" alt="{escape(alt)}" width="800" height="640" fetchpriority="high" /></div>'
    hero = f'''<section class="mp-hero"><div class="container mp-hero-grid">
        <div class="mp-hero-copy"><p class="section-eyebrow">Your partner in print</p>
        <h1>Precision.<br />Performance.<br /><span class="text-gold">Partnership.</span></h1>
        <span class="gold-rule" aria-hidden="true"></span>
        <p>Delivering premium offset printing consumables, pressroom chemistry, blankets and printing solutions engineered for consistent quality and performance.</p>
        <div class="mp-actions"><a href="/products" class="btn btn-gold">Explore Products {arrow()}</a><a href="#site-footer" class="btn btn-ghost">Get In Touch</a></div></div>
        {visual}
    </div></section>'''
    introduction = '''<section class="home-intro"><div class="container intro-grid"><div><p class="section-eyebrow">Chemo Graphic International</p><h2>A lasting partnership.<br />A consistent impression.</h2></div><div><p>Since 1976, our journey has been shaped by a belief in quality, trusted relationships and service to the printing industry.</p><p>We supply offset printing consumables, pressroom chemistry, blankets, underpacking and related equipment for commercial, security and currency document printing.</p><a href="/about" class="text-link">Discover our story &rarr;</a></div></div></section>'''
    range_products = homepage_products()
    product_range = f'''<section class="home-range"><div class="container"><div class="section-heading-row"><div><p class="section-eyebrow">Our Product Range</p><h2>Wide Range of Printing &amp; Pressroom Solutions</h2></div><a href="/products" class="text-link">Explore the range &rarr;</a></div>
        <div class="home-product-grid">{cards(range_products, compact=True)}</div>
        </div></section>'''
    customer = '<div class="container home-customers">' + read('content/customers.html').replace(
        'id="customerTrack"', f'id="customerTrack" data-images="{runtime_images("/company-testimonials/logos/")}"') + '</div>'
    preview = '<section class="home-partners" id="partners" aria-labelledby="partnersTitle"><div class="container"><div class="section-heading-row"><div><p class="section-eyebrow">Our partners</p><h2 id="partnersTitle">Partnerships built on trust.</h2></div></div><div class="partner-grid">' + partner_cards() + '</div></div></section>'
    why = '''<section class="why-section"><div class="container"><p class="section-eyebrow">Why choose Chemo Graphic International</p><h2>Committed to every impression.</h2><div class="why-grid">
        <article><span>01</span><h3>Experience that matters</h3><p>Serving the offset printing industry with quality consumables and technical expertise since 1976.</p></article>
        <article><span>02</span><h3>A considered product range</h3><p>Consumables and equipment for commercial, security and currency printing.</p></article>
        <article><span>03</span><h3>Trusted partnerships</h3><p>International manufacturing brands alongside our in-house product ranges.</p></article>
        <article><span>04</span><h3>People beside you</h3><p>Product consultancy and technical support shaped around your pressroom.</p></article>
        </div></div></section>'''
    page('/', 'Your Partner in Print', 'Specialist supplier of offset printing consumables, pressroom chemistry, blankets, underpacking and related equipment.', hero + introduction + product_range + customer + preview + why, 'home')


def about():
    content = read('partials/about-intro.html')
    content += read('content/journey.html')
    content += team_section()
    page('/about', 'Know Us', 'Discover our company story, from our founding in 1976 to the partnerships and people behind our journey.', content, 'about')


def product_pages():
    overview = read('partials/products-intro.html').replace('{{brochure_url}}', asset(DATA['brochure']))
    overview += brand_browser()
    page('/products', 'Our Products', 'Explore printing blankets, blanket bars, underpacking, chemicals, creasing matrix, autowash cloth and finishing products.', '<div class="brand-products-page">' + overview + '</div>', 'products')
    for landing in CATEGORY_LANDINGS.values():
        category_page(landing)
    conti_mbb_page()
    strip_coat_page()


def conti_mbb_page():
    product = next(p for p in PRODUCTS if p['slug'] == CONTI_MBB_ID)
    manufacturer = BRANDS[product['manufacturer']]
    manufacturer_name = escape(manufacturer['name'])
    manufacturer_url = brand_destination(manufacturer)
    association = f'Manufacturer: <a class="text-link" href="{manufacturer_url}" target="_blank" rel="noopener noreferrer">{manufacturer_name}</a>'
    card = category_brand_card(manufacturer, manufacturer_url, f'{manufacturer_name} {product["name"]}')
    product_detail(product, CONTI_MBB_ID, CATEGORY_LANDINGS['blankets'], association, [card])


def strip_coat_page():
    category = next(c for c in CATEGORIES if c['id'] == 'printing-blankets')
    product = next(p for p in category['items'] if p['id'] == STRIP_COAT_ID)
    urls = {b['brand']: b['url'] for b in category['brands']}
    urls['mtech'] = '/products/#browse-mtech'
    cards = [category_brand_card(BRANDS[identity], urls[identity],
                                 f'{BRANDS[identity]["browser_name"]} and {product["name"]}')
             for identity in product['associated_brands']]
    product_detail(product, STRIP_COAT_ID, CATEGORY_LANDINGS[STRIP_COAT_ID],
                   'Associated brands: M-Tech and Strip Plate', cards)


def product_hero(name, description, image, identity, breadcrumbs, association, onward):
    photo = asset('/assets/img/' + image)
    tds = tds_action(identity)
    tds_row = f'<div class="product-detail-tds">{tds}</div>' if tds else ''
    return f'''<section class="product-detail"><div class="container">
        <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span>
            <a href="/products">Products</a><span aria-hidden="true">/</span>{breadcrumbs}<span aria-current="page">{escape(name)}</span></nav>
        <div class="product-detail-grid">
            <div class="product-detail-image"><img src="{photo}" alt="{escape(product_enquiry_data()[identity], quote=True)}" width="900" height="660" fetchpriority="high" /></div>
            <div><p class="section-eyebrow">Our product range</p><h1>{escape(name)}</h1><span class="gold-rule" aria-hidden="true"></span>
                <p class="detail-description">{escape(description)}</p>
                {association}
                <div class="mp-actions"><a class="btn btn-gold" {enquiry_attributes(identity)}>Enquire About This Product {arrow()}</a>{onward}</div>
                {tds_row}
            </div>
        </div></div></section>'''


def product_detail(product, identity, category, association, cards):
    breadcrumbs = (f'<a href="{category_url(category)}">{escape(category["title"])}</a>'
                   '<span aria-hidden="true">/</span>')
    onward = f'<a class="text-link" href="/products">All Products {arrow()}</a>'
    content = product_hero(product['name'], product['description'], product['image'], identity,
                           breadcrumbs, f'<p>{association}</p>', onward)
    content += f'<section class="category-landing container"><h2>Brands</h2><div class="category-manufacturer-grid product-detail-brands">{"".join(cards)}</div></section>'
    page(PRODUCT_DETAIL_ROUTES[identity], product['name'], product['description'], content, 'products')


def brand_destination(brand):
    portfolio = next((p for p in DATA['brand_portfolios'] if p['brand'] == brand['id']), {})
    return portfolio.get('route', brand['url'])


def category_products(landing):
    products = product_enquiry_data()
    owners = {}
    for brand, groups in brand_browser_data().items():
        for group in groups:
            for product in group['products']:
                identity = product['id']
                owners.setdefault(identity, []).append(brand)
    if 'product_ids' in landing:
        identities = list(landing['product_ids'])
        if 'product_group' in landing:
            category = next(c for c in CATEGORIES if c['id'] == landing['category'])
            identities.extend(i['id'] for i in category['items'] if i.get('group') == landing['product_group'])
        groups = {}
    else:
        category_id = landing['category']
        category = next(c for c in CATEGORIES if c['id'] == category_id)
        groups = {brand: {} for brand in landing['brands']}
        identities = [i['id'] for i in category['items'] if any(b in groups for b in owners.get(i['id'], []))]
        for portfolio in DATA['brand_portfolios']:
            if portfolio['brand'] in groups:
                identities.extend(record['id'] for family in portfolio['families'] for record in family['products']
                                  if record.get('category', family['category']) == category_id)
        identities.extend(landing.get('unassigned_ids', []))
    excluded = set(landing.get('exclude_product_ids', []))
    for identity in identities:
        if identity in excluded:
            continue
        if identity in products:
            for brand in owners.get(identity, [None]):
                groups.setdefault(brand, {})[identity] = products[identity]
    if landing.get('brands'):
        assert set(groups) - {None} == set(landing['brands']), f'Unexpected manufacturer in {landing["slug"]}'
    return groups


def category_photos(landing):
    """Resolve only catalogue-backed product images, showing shared assets once."""
    products = {p['id']: p for p in consolidated_product_slides()}
    identities = [identity for group in category_products(landing).values() for identity in group]
    for key in landing.get('related', []):
        identities.extend(identity for group in category_products(CATEGORY_LANDINGS[key]).values() for identity in group)
    identities.extend(landing.get('featured_photo_ids', []))
    roots = {p['slug']: p for p in PRODUCTS}
    items = {item['id']: item for category in CATEGORIES for item in category['items']}
    photos = {}
    for identity in dict.fromkeys(identities):
        product = products[identity]
        item = items.get(identity, {})
        image = product.get('image') or roots.get(item.get('product_slug'), {}).get('image')
        if image:
            photos.setdefault(image, {'image': image, 'name': product['name'], 'ids': []})['ids'].append(identity)
    return list(photos.values())


def category_intro(landing):
    photos = category_photos(landing)
    detail_id = landing.get('detail_product_id')
    if detail_id:
        photo = next(photo for photo in photos if detail_id in photo['ids'])
        onward = (f'<a class="text-link" href="{PRODUCT_DETAIL_ROUTES[detail_id]}">'
                  f'{escape(product_enquiry_data()[detail_id])} {arrow()}</a>')
        return product_hero(landing['title'], landing['description'], photo['image'], detail_id, '', '', onward)

    visual = ''
    if len(photos) > 1:
        slides = [dict(p, id=p['ids'][0]) for p in photos]
        visual = slideshow(slides, 'category-slideshow', landing['title'] + ' product photographs')
    elif photos:
        photo = photos[0]
        visual = f'<div class="category-single-photo"><img src="{asset("/assets/img/" + photo["image"])}" alt="{escape(photo["name"], quote=True)}" width="800" height="640" fetchpriority="high" /></div>'
    return f'''<section class="page-intro"><div class="container">
        <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span>
            <a href="/products">Products</a><span aria-hidden="true">/</span><span aria-current="page">{escape(landing['title'])}</span></nav>
        <div class="category-intro-grid{' category-intro-no-photo' if not photos else ''}"><div><p class="section-eyebrow">Product Categories</p>
            <h1>{escape(landing['title'])}</h1><p class="intro-description">{escape(landing['description'])}</p></div>
            {visual}
        </div></div></section>'''


def category_brand_card(brand, url, context):
    external = ' target="_blank" rel="noopener noreferrer"' if url.startswith('https://') else ''
    if url.startswith('/brands/'):
        url = url.rstrip('/') + '/'
    return f'''<article class="category-manufacturer-card partner-brand-{brand['id']}">
        <a class="category-manufacturer" href="{escape(url, quote=True)}"{external}>
            <span class="partner-logo-wrap partner-logo-wrap-light">{brand_visual(brand, 'category-manufacturer-logo')}</span>
        </a>
        <a class="btn btn-gold" {range_enquiry_attributes(context)} aria-label="Enquire about {escape(context, quote=True)}">Enquire</a>
    </article>'''


def category_page(landing):
    title = landing['title']
    description = landing['description']
    cards = []
    groups = category_products(landing)
    related = [CATEGORY_LANDINGS[key] for key in landing.get('related', [])]
    for category in related:
        for brand_id in category_products(category):
            if brand_id:
                groups.setdefault(brand_id, {})
    for brand_id in groups:
        if not brand_id:
            continue
        brand = BRANDS[brand_id]
        name = brand.get('browser_name', brand['name'])
        context = f'{name} {title}'
        cards.append(category_brand_card(brand, brand_destination(brand), context))
    brand_content = (f'<div class="category-manufacturer-grid">{"".join(cards)}</div>' if cards else
                     f'<p>Ask us about available brands.</p><a class="btn btn-gold" {range_enquiry_attributes(title)} '
                     f'aria-label="Enquire about {escape(title, quote=True)}">Enquire</a>')
    related_links = ''.join(f'<li><a href="{category_url(category)}">{escape(category["title"])} {arrow()}</a></li>'
                            for category in related)
    related_nav = (f'<section class="category-navigation" aria-labelledby="relatedCategories"><h2 id="relatedCategories">Related Categories</h2>'
                   f'<ul>{related_links}</ul></section>') if related_links else ''
    content = category_intro(landing)
    content += f'''<div class="category-landing container">
        <section aria-labelledby="categoryBrands"><h2 id="categoryBrands">Brands</h2>{brand_content}</section>
        {related_nav}
    </div>'''
    page(category_url(landing), title, description, '<div class="category-page">' + content + '</div>', 'products')


def resolve_brand_product(portfolio, family, record):
    category_id = record.get('category', family['category'])
    category = next(c for c in CATEGORIES if c['id'] == category_id)
    product, item = {}, {}
    if record.get('category_item'):
        item = next(i for i in category['items'] if i['name'] == record['category_item'])
        assert item['manufacturer']['brand'] == portfolio['brand'], 'Brand/category ownership mismatch'
        name = item['name']
        image_product = item.get('image_product') or item.get('product_slug')
        if image_product:
            product = next(p for p in PRODUCTS if p['slug'] == image_product)
    elif record.get('product_slug'):
        product = next(p for p in PRODUCTS if p['slug'] == record['product_slug'])
        assert product.get('manufacturer') == portfolio['brand'], 'Brand/product ownership mismatch'
        name = product['name']
    else:
        name = record['name']
    return {
        'id': record['id'],
        'name': name,
        'display_name': record.get('display_name', name),
        'image': record.get('image') or item.get('image') or product.get('image', ''),
        'description': record.get('description') or item.get('description') or product.get('description', ''),
        'thicknesses_microns': item.get('thicknesses_microns', []),
    }


def record_manufacturer(portfolio, family, record):
    if record.get('product_slug'):
        return next(p for p in PRODUCTS if p['slug'] == record['product_slug']).get('manufacturer', portfolio['brand'])
    if record.get('category_item'):
        category = next(c for c in CATEGORIES if c['id'] == record.get('category', family['category']))
        item = next(i for i in category['items'] if i['name'] == record['category_item'])
        root = next((p for p in PRODUCTS if p['slug'] == item.get('product_slug')), {})
        return root.get('manufacturer') or item.get('manufacturer', {}).get('brand')
    return portfolio['brand']


def brand_browser_data():
    """Derive brand groups from published family references and canonical ownership."""
    result = {brand['id']: [] for brand in DATA['brands']}
    placed = {brand['id']: set() for brand in DATA['brands']}
    def add(brand_id, group_name, product, destination):
        if brand_id not in result or product['id'] in placed[brand_id]:
            return
        group = next((g for g in result[brand_id] if g['name'] == group_name), None)
        if group is None:
            group = {'name': group_name, 'products': [], 'destination': destination}
            result[brand_id].append(group)
        group['products'].append(dict(product, url=enquiry_url(product['id']), enquiry=True))
        placed[brand_id].add(product['id'])
    for portfolio in DATA['brand_portfolios']:
        if not portfolio.get('enabled', True) or not portfolio.get('published', True):
            continue
        for family in portfolio['families']:
            if not family.get('enabled', True) or not family.get('published', True):
                continue
            for record in family['products']:
                if not record.get('enabled', True) or not record.get('published', True):
                    continue
                if record_manufacturer(portfolio, family, record) != portfolio['brand']:
                    continue
                product = resolve_brand_product(portfolio, family, record)
                product.update(url='#site-footer', enquiry=True)
                name = range_title(family['name'])
                add(portfolio['brand'], name, product, BRANDS[portfolio['brand']]['url'] + '#' + family['id'])
    for category in CATEGORIES:
        for item in category['items']:
            if not item.get('show_in_portfolio', True) or not item.get('enabled', True) or not item.get('published', True):
                continue
            root = next((p for p in PRODUCTS if p['slug'] == item.get('product_slug')), {})
            if not root.get('enabled', True) or not root.get('published', True):
                continue
            brand_ids = item.get('associated_brands') or [root.get('manufacturer') or item.get('manufacturer', {}).get('brand')]
            product = {'id': item['id'], 'name': root.get('name', item['name']) if item['id'] == root.get('slug') else item['name'],
                       'description': item.get('description') or root.get('description', ''),
                       'image': item.get('image') or root.get('image'),
                       'url': item.get('url') or ('/products/' + root['slug'] if root else '#site-footer'),
                       'enquiry': not item.get('url') and not root}
            for brand_id in brand_ids:
                if brand_id in BRANDS:
                    brand = BRANDS[brand_id]
                    group_name = range_title(brand.get('browser_groups', {}).get(category['id'], category['name']))
                    add(brand_id, group_name, product, brand['url'])
    for root in PRODUCTS:
        brand_id = root.get('manufacturer')
        if brand_id not in BRANDS or not root.get('enabled', True) or not root.get('published', True):
            continue
        brand = BRANDS[brand_id]
        category = next((c for c in CATEGORIES if c['id'] == root.get('catalogue')), {})
        group_name = range_title(brand.get('browser_groups', {}).get(category.get('id'), category.get('name', 'Product Range')))
        add(brand_id, group_name, dict(root, id=root['slug'], url='/products/' + root['slug'], enquiry=False), brand['url'])
    for brand in DATA['brands']:
        order = [range_title(group) for group in brand.get('browser_group_order', [])]
        result[brand['id']].sort(key=lambda group: order.index(group['name']) if group['name'] in order else len(order))
    return result


def brand_browser():
    boxes = []
    groups_by_brand = brand_browser_data()
    # Preserve existing product/bookmark hashes without a second browsing interface.
    aliases = {brand['id']: {} for brand in DATA['brands']}
    fallbacks = {'press-room-chemistry': 'mtech', 'printing-blankets': 'image',
                 'security-papers-substrates': 'mpack', 'die-making-die-cutting-consumables': 'sigma'}
    def add_alias(anchor, brand, url='#site-footer'):
        if not anchor:
            return
        existing = next((values for values in aliases.values() if anchor in values), None)
        if existing is not None:
            if url.startswith('/products/'):
                existing[anchor] = url
            return
        aliases[brand if brand in BRANDS else 'image'][anchor] = url
    for category in CATEGORIES:
        fallback = fallbacks[category['id']]
        add_alias(category['id'], fallback)
        for item in category['items']:
            root = next((p for p in PRODUCTS if p['slug'] == item.get('product_slug')), {})
            brand = item.get('manufacturer', {}).get('brand') or root.get('manufacturer') or next(iter(item.get('associated_brands', [])), fallback)
            add_alias(item.get('anchor'), brand, PRODUCT_DETAIL_ROUTES.get(item['id']) or item.get('url') or ('/products/' + root['slug'] if root else '#site-footer'))
        for group in category.get('groups', []):
            add_alias(group['id'], fallback)
    for product in PRODUCTS:
        add_alias(product['catalogue_anchor'], product.get('manufacturer') or fallbacks.get(product.get('catalogue'), 'image'), '/products/' + product['slug'])
    def link_attributes(url):
        return ' target="_blank" rel="noopener noreferrer"' if url.startswith('http') else ''
    def product_row(product, brand_id):
        name = escape(product.get('display_name', product['name']))
        description = escape(product['description'])
        enquiry = (f'<a class="brand-product" data-product-id="{product["id"]}" {product_link_attributes(product["id"])}>'
                   f'<span>{name}<small class="brand-product-description">{description}</small></span>{arrow()}</a>')
        tds = tds_action(product['id'], brand_id)
        return f'<div class="brand-product-actions">{enquiry}{tds}</div>' if tds else enquiry
    for brand in DATA['brands']:
        name = brand.get('browser_name', brand['name'])
        categories = []
        for index, group in enumerate(groups_by_brand[brand['id']]):
            products = group['products']
            preview_count = 3 if brand['id'] == 'image' and group['destination'].endswith('#blankets-underlay') else 2
            extra = len(products) > preview_count
            identity = f'browse-{brand["id"]}-category-{index}'
            preview = ''.join(product_row(p, brand['id']) for p in products[:preview_count])
            more = ''.join(product_row(p, brand['id']) for p in products[preview_count:])
            destination = group['destination']
            categories.append(f'''<section class="brand-category">
                <h4><button type="button" class="brand-category-toggle" data-category-toggle aria-expanded="{'false' if extra else 'true'}" aria-controls="{identity}"><span>{escape(group['name'])}</span><span class="category-count">{len(products)} {'product' if len(products) == 1 else 'products'} <span aria-hidden="true">⌄</span></span></button></h4>
                {'<div class="brand-product-list">' + preview + '</div>' if extra else ''}
                <div id="{identity}" class="brand-product-list"{' hidden' if extra else ''}>{more if extra else preview}</div>
                {f'<a class="text-link brand-view-more" href="{escape(destination, quote=True)}"{link_attributes(destination)}>View More {arrow()}</a>' if extra else ''}
                </section>''')
        contents = '<div class="brand-category-grid">' + ''.join(categories) + '</div>' if categories else f'<p class="brand-range-note">Contact our team for {escape(name)} product availability. <a href="#site-footer" data-enquiry-product="{escape(name, quote=True)} product range" class="text-link">Enquire {arrow()}</a></p>'
        panel_id = 'brand-panel-' + brand['id']
        name_id = 'brand-name-' + brand['id']
        brand_url = brand_destination(brand)
        toggle_label = escape('Expand ' + name + ' products', quote=True)
        brand_description = range_title(brand.get('browser_description', 'Printing consumables and accessories'))
        legacy_targets = {'/products/' + p['slug']: enquiry_url(p['slug']) for p in PRODUCTS}
        legacy_targets[CONTI_MBB_ROUTE.rstrip('/')] = CONTI_MBB_ROUTE
        anchors = ''.join(f'<a id="{escape(anchor, quote=True)}" class="brand-catalogue-anchor" href="{escape(legacy_targets.get(url, url), quote=True)}" tabindex="-1" aria-hidden="true"></a>' for anchor, url in aliases[brand['id']].items())
        boxes.append(f'''<article class="brand-box" id="browse-{brand['id']}" data-brand-id="{brand['id']}" aria-labelledby="{name_id}">{anchors}
            <header class="brand-box-header"><div class="brand-box-logo">{brand_visual(brand, 'brand-banner-image')}</div><div class="brand-box-copy"><span class="brand-box-name" id="{name_id}">{escape(name)}</span><span>{escape(brand_description)}</span></div>
            <div class="brand-header-actions"><a class="btn btn-ghost brand-view-link" href="{escape(brand_url, quote=True)}"{link_attributes(brand_url)}>View Brand {arrow()}</a><button type="button" class="brand-box-chevron" data-brand-toggle aria-expanded="false" aria-controls="{panel_id}" aria-label="{toggle_label}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg></button></div></header>
            <div id="{panel_id}" class="brand-panel" role="region" aria-labelledby="{name_id}" aria-hidden="true" hidden inert><div class="brand-panel-inner">{contents}</div></div>
            </article>''')
    return '<section class="brand-browser container" aria-labelledby="brandBrowserTitle"><h2 id="brandBrowserTitle">Browse by Brand</h2><div class="brand-box-grid">' + ''.join(boxes) + '</div></section>'


def consolidated_product_slides():
    """One published product per stable ID, regardless of catalogue/brand placement."""
    products = {}
    records = PRODUCTS + [i for c in CATEGORIES for i in c['items']] + [g for c in CATEGORIES for g in c.get('groups', [])]
    records += [r for p in DATA['brand_portfolios'] for f in p['families'] for r in f['products']]
    inactive = {p.get('id') or p.get('slug') for p in records if not p.get('enabled', True) or not p.get('published', True)}
    def add(product):
        if not product.get('enabled', True) or not product.get('published', True):
            return
        identity = product.get('id') or product['slug']
        if identity in inactive:
            return
        if identity not in products:
            products[identity] = dict(product, id=identity)
        elif not products[identity].get('image') and product.get('image'):
            products[identity]['image'] = product['image']
    for product in PRODUCTS:
        add(product)
    for category in CATEGORIES:
        if not category.get('enabled', True) or not category.get('published', True):
            continue
        for item in category['items']:
            if not item.get('show_in_portfolio', True):
                continue
            reference = next((p for p in PRODUCTS if p['slug'] == item.get('product_slug')), {})
            add(dict(item, image=item.get('image') or (reference.get('image') if item['id'] == reference.get('slug') else '')))
        for group in category.get('groups', []):
            add(group)
    for portfolio in DATA['brand_portfolios']:
        if not portfolio.get('enabled', True) or not portfolio.get('published', True):
            continue
        for family in portfolio['families']:
            if not family.get('enabled', True) or not family.get('published', True):
                continue
            for record in family['products']:
                if record.get('enabled', True) and record.get('published', True):
                    if record_manufacturer(portfolio, family, record) != portfolio['brand']:
                        continue
                    add(resolve_brand_product(portfolio, family, record))
    return list(products.values())


def homepage_products():
    """Homepage placements reference existing catalogue identities, including groups."""
    products = {product['id']: product for product in consolidated_product_slides()}
    output = []
    for identity in DATA['homepage_product_ids']:
        if identity not in products:
            continue
        product = products[identity]
        output.append(dict(product, slug=product.get('slug', identity),
                           label=product.get('label', product['name']),
                           catalogue_anchor=product.get('catalogue_anchor') or product.get('anchor') or identity))
    return output


def homepage_slides():
    """Follow Product Range placements and show photographed variants with their category."""
    products = {p['id']: p for p in consolidated_product_slides()
                if p.get('image') and p.get('homepage_hero', True)}
    placements = DATA['homepage_product_ids'].copy()
    placements.remove('underpacking')
    placements.insert(placements.index('blanket-bars'), 'underpacking')
    standalone = set(placements)
    slides = {}
    for identity in dict.fromkeys([*placements, *CATEGORY_LANDINGS]):
        landing = CATEGORY_LANDINGS.get(identity)
        groups = category_products(landing) if landing else {}
        if identity == 'underpacking':
            slides.update(dict.fromkeys([*groups['mpack'], *groups['marks-3zet']]))
        else:
            slides[identity] = None
            slides.update(dict.fromkeys(product_id for group in groups.values()
                                        for product_id in group if product_id not in standalone))

    return [dict(products[identity], image=products[identity].get('homepage_hero_image', products[identity]['image']),
                 name=CATEGORY_LANDINGS[identity]['title'] if products[identity].get('homepage_hero_category_title')
                 else products[identity]['name'])
            for identity in slides if identity in products]


def brand_page(portfolio):
    brand = BRANDS[portfolio['brand']]
    content = read('partials/brand-hero.html')
    heading = range_title(portfolio['heading'])
    active_families = [f for f in portfolio['families'] if f.get('enabled', True) and f.get('published', True)]
    products_with_photos = [resolve_brand_product(portfolio, family, record)
                            for family in active_families for record in family['products'] if record.get('enabled', True) and record.get('published', True) and record_manufacturer(portfolio, family, record) == portfolio['brand']]
    lead_product = portfolio.get('hero_lead_product')
    slides = ([next(p for p in PRODUCTS if p['slug'] == lead_product)] if lead_product else []) + products_with_photos
    photos = {}
    for slide in slides:
        photos.setdefault(slide.get('image') or slide.get('id') or slide['slug'], slide)
    slides = list(photos.values())
    hero_visual = slideshow(slides, 'image-brand-hero-photo', portfolio['name'] + ' product photographs')
    if portfolio.get('hero_placeholder'):
        hero_visual = f'<figure class="image-brand-hero-photo"><div class="image-photo-placeholder"><span>{escape(portfolio["name"])}</span><p>{escape(range_title(active_families[0]["name"]))}</p><small>Product photograph to follow</small></div></figure>'
    brand_story = ''
    if portfolio.get('story'):
        brand_story = f'<section class="image-brand-story"><div class="container intro-grid"><h2>{escape(portfolio["story_heading"])}</h2><p>{escape(portfolio["story"])}</p></div></section>'
    values = {
        'brand_id': portfolio['brand'],
        'name': escape(portfolio['name']), 'eyebrow': escape(portfolio['eyebrow']),
        'logo': asset(portfolio.get('logo', brand['image'])), 'heading': escape(heading).replace('Solutions. Built', 'Solutions.<br />Built'),
        'intro_copy': ''.join('<p>' + escape(paragraph) + '</p>' for paragraph in portfolio.get('intro_paragraphs', [portfolio['description']])),
        'brand_story': brand_story,
        'hero_visual': hero_visual,
        'first_family': active_families[0]['id']
    }
    for key, value in values.items():
        content = content.replace('{{' + key + '}}', value)
    families = []
    for family in active_families:
        products = []
        for record in family['products']:
            if not record.get('enabled', True) or not record.get('published', True):
                continue
            if record_manufacturer(portfolio, family, record) != portfolio['brand']:
                continue
            product = resolve_brand_product(portfolio, family, record)
            name = product['display_name']
            photo = record.get('card_image', product['image'])
            description = product['description']
            if photo:
                image_url = asset('/assets/img/' + photo)
                visual = f'<img src="{image_url}" alt="{escape(name)}" loading="lazy" width="640" height="440" />'
            else:
                visual = f'<div class="image-photo-placeholder"><span aria-hidden="true">{escape(portfolio["name"])}</span><p>{escape(name)}</p><small>Product photograph to follow</small></div>'
            action = 'View Product' if product['id'] == CONTI_MBB_ID else 'Enquire'
            thicknesses = ''.join(f'<li>{value} µm</li>' for value in product['thicknesses_microns'])
            sizes = (f'<h4 class="product-thickness-title">Available Thicknesses</h4>'
                     f'<ul class="product-thicknesses">{thicknesses}</ul>') if thicknesses else ''
            link = product_link_attributes(product['id'])
            tds = tds_action(product['id'], brand['id'])
            visual = f'<div class="image-product-photo">{visual}</div>'
            copy = (f'<span class="image-product-brand">{escape(portfolio["name"])}</span>'
                    f'<h3>{escape(name)}</h3><p>{escape(description)}</p>{sizes}')
            if tds:
                enquiry = (f'<a class="text-link image-product-enquire-link" {link} '
                           f'aria-label="{action} about {escape(name, quote=True)}">{action} {arrow()}</a>')
                card = (f'{visual}<div class="image-product-copy">{copy}'
                        f'<div class="image-product-actions">{enquiry}{tds}</div></div>')
            else:
                card = (f'<a class="image-product-enquiry" {link}>{visual}<div class="image-product-copy">'
                        f'{copy}<span class="text-link">{action} {arrow()}</span></div></a>')
            products.append(f'<article class="image-product-card">{card}</article>')
        families.append(f'''<section class="image-family" id="{family['id']}" aria-labelledby="family-{family['id']}"><div class="section-heading-row"><h2 id="family-{family['id']}">{escape(range_title(family['name']))}</h2></div><div class="image-product-grid">{''.join(products)}</div></section>''')
    range_heading = '<h2 class="section-title">' + escape(portfolio['range_heading']) + '</h2>' if portfolio.get('range_heading') else ''
    content += '<div class="container image-portfolio">' + range_heading + ''.join(families) + '</div>'
    page(brand_destination(brand), portfolio['name'] + ' - ' + heading, portfolio['description'], content, 'products')


def other_pages():
    for portfolio in DATA['brand_portfolios']:
        brand_page(portfolio)
    thanks = intro('Thank you', 'Thanks for reaching out.', 'Your enquiry has been submitted. Our team looks forward to helping with your printing requirements.')
    thanks += '<div class="container thanks-actions"><a href="/" class="btn btn-gold">Return Home &rarr;</a><a href="/products" class="text-link">Explore Products &rarr;</a></div>'
    page('/thank-you.html', 'Thank You', 'Thank you for contacting Chemo Graphic International.', thanks, '')


if __name__ == '__main__':
    home()
    about()
    product_pages()
    other_pages()
    redirects = ['/products.html /products/ 301', '/assets/css/pages.css /assets/css/style.css 301']
    redirects += [f'/products/strip-plate{suffix} {STRIP_COAT_ROUTE} 301' for suffix in ['', '/', '/index.html']]
    redirects += [f'/brands/continental{suffix} {BRANDS["continental"]["url"]} 301'
                  for suffix in ['', '/', '/index.html']]
    redirects += [f'{path} /about/#team 301' for path in ['/about/team', '/about/team/', '/about/team/index.html']]
    # Redirect-only HTML supports plain static servers without _redirects handling.
    (ROOT / 'about/team/index.html').write_text(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=/about/#team"><title>Meet Our Team — Know Us</title><link rel="canonical" href="{DATA["site_url"]}/about/"></head>
<body><script>window.location.replace('/about/#team');</script><a href="/about/#team">Meet Our Team on Know Us</a></body></html>
''', encoding='utf-8')
    direct_slugs = {landing['slug'] for landing in CATEGORY_LANDINGS.values()} | {CONTI_MBB_ID}
    for product in PRODUCTS:
        identity = product['slug']
        destination = CONTI_MBB_ROUTE if identity == CONTI_MBB_ID else enquiry_url(identity)
        paths = []
        if identity not in direct_slugs:
            paths = ['/products/' + identity + suffix for suffix in ['', '/', '/index.html']]
        paths += ['/' + identity + suffix for suffix in ['', '/', '.html', '/index.html']]
        redirects += [f'{path} {destination} 301' for path in paths]
        if identity in direct_slugs:
            continue
        legacy = ROOT / 'products' / identity / 'index.html'
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={escape(destination, quote=True)}"><title>Product enquiry</title><link rel="canonical" href="{DATA["site_url"]}/products/"></head>
<body><script>window.location.replace({json.dumps(destination)});</script><a href="{escape(destination, quote=True)}">Enquire about {escape(product['name'])}</a></body></html>
''', encoding='utf-8')
    for portfolio in DATA['brand_portfolios']:
        if 'route' in portfolio:
            continue
        name = portfolio['brand']
        redirects.extend(f'/{name}-brand{suffix} {canonical_route(BRANDS[name]["url"])} 301'
                         for suffix in ['', '/', '.html', '/index.html'])
    # Hosts resolve directory index pages directly. Keep the legacy image alias
    # last because Cloudflare counts every rule after the first wildcard as dynamic.
    redirects.append('/images/about/* /public/images/about/:splat 200')
    (ROOT / '_redirects').write_text('\n'.join(redirects) + '\n', encoding='utf-8')
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sitemap += ''.join(f'  <url><loc>{DATA["site_url"]}{canonical_route(route)}</loc></url>\n'
                       for route in PAGES if route != '/thank-you.html')
    (ROOT / 'sitemap.xml').write_text(sitemap + '</urlset>\n', encoding='utf-8')
    (ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {DATA["site_url"]}/sitemap.xml\n', encoding='utf-8')
    discovery = ['Chemo Graphic International supplies offset printing consumables, pressroom chemistry, blankets and related printing solutions.', '', 'Primary pages:']
    discovery += [DATA['site_url'] + path for path in ['/', '/about/', '/about/#team', '/products/', '/#partners', '/#site-footer']]
    discovery += ['', 'Individual product enquiries open the shared form on /products/.']
    discovery += ['', 'Contact:', 'Email: info@chemo.in', 'Phone: +91 96198 88755', 'WhatsApp: https://wa.me/919619888755']
    (ROOT / 'llms.txt').write_text('\n'.join(discovery) + '\n', encoding='utf-8')
    print(f'Built {len(PAGES)} pages using shared navigation, footer, product and team data.')
