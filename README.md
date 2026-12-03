# Chemo Graphic International

Marketing website for **Chemo Graphic International** — a supplier of world-class print
consumables, press room chemistry, printing blankets and machinery for the graphic arts,
commercial, security and currency printing industries.

Inspired by the layout/content of [moneda-tech.com](http://moneda-tech.com) and
[chemo.in](https://chemo.in), rebuilt with a **black / dark-grey + gold** theme
(brand gold `#D2AE6D`, sampled from the logo).

## Structure

```
chemo-graphic-international/
├── index.html        # Generated homepage
├── about/            # Company story and /about/team
├── products/         # Product overview and eleven product pages
├── partners/         # Full manufacturer directory
├── contact/          # Contact details and Netlify enquiry form
├── site/             # Shared editable content, templates and product/team data
├── scripts/          # Static build and source checks
└── assets/
    ├── css/style.css # Theme + layout (responsive)
    ├── js/main.js    # Navigation, theme, scroll reveal, customer marquee and enquiry prefill
    └── img/logo.png  # Brand logo
```

Static HTML site, built with Python's standard library. Fonts (Cormorant Garamond + Jost)
and Font Awesome icons are loaded from CDNs. No JavaScript framework or package installation is needed.

## Editing and building the multi-page site

Edit the shared source files, then regenerate the checked-in HTML:

```bash
python scripts/build_site.py
```

- `site/data.json`: products, four portfolio categories, manufacturers, team members, canonical domain and hero image configuration.
- `site/partials/`: shared header and footer.
- `site/content/`: original company story and customer marquee.
- `site/partials/contact-form.html`: the original Netlify form, rendered once inside the footer of each page.
- Manufacturer cards and category-logo rows are generated from the same `brands` records in `site/data.json`. Category association URLs preserve the existing manufacturer destinations.
- `site/legacy/`: existing Image and Sigma brand page content.
- `assets/css/pages.css`: responsive multi-page layouts layered over the existing design system.

The build writes the homepage, About, Team, the category-based Products portfolio, eleven product pages,
the existing brand pages and thank-you page. It also updates Netlify `_redirects`,
`sitemap.xml` and `robots.txt`. Both Products entrypoints remain identical.

### Replacing the hero placeholder

Add your photograph under `assets/img/`, set `hero_image` in `site/data.json` to its
root-relative path (for example `/assets/img/home-hero.jpg`), set `hero_image_alt`,
and run the build. An empty `hero_image` uses `assets/img/hero-placeholder.svg`.
The responsive image container uses `object-fit: cover`; no layout changes are needed.

### Local checks

```bash
python scripts/check_site.py
node --check assets/js/main.js
node --check assets/js/theme.js
git diff --check
```

The local source check validates generated routes, local assets, product coverage,
shared navigation, headings and the preserved catalogue content. The contact form
retains Netlify Forms attributes and its `/thank-you.html` success destination.

Partners lives only at `/#partners`. Contact links target `#site-footer` on the
current page. There are no standalone Partners or Contact pages. Product links
without a dedicated detail page scroll to the footer and prefill Product of interest.
The header contains Home, About Us (with About Us / Meet Our Team dropdown),
Products (direct link), Contact, and the theme toggle. Partners remains linked in
the footer and displayed on the homepage, with no header tab.

Promotional enquiry banners have been removed. The About page retains a plain
Meet Our Team preview on its normal page background. Both portrait areas use
matching 4:5 image frames with cover fitting; positioning is scoped to each person
using `portrait-kirit` and `portrait-vivek` classes in `assets/css/pages.css`.

## Run locally

```bash
cd chemo-graphic-international
python -m http.server 8123
# open http://127.0.0.1:8123/index.html
```
