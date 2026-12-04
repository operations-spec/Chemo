# Chemo Graphic International

Marketing website for **Chemo Graphic International** â€” a supplier of world-class print
consumables, press room chemistry, printing blankets and machinery for the graphic arts,
commercial, security and currency printing industries.

Inspired by the layout/content of [moneda-tech.com](http://moneda-tech.com) and
[chemo.in](https://chemo.in), rebuilt with a **black / dark-grey + gold** theme
(brand gold `#D2AE6D`, sampled from the logo).

## Structure

```
chemo-graphic-international/
â”œâ”€â”€ index.html        # Generated homepage
â”œâ”€â”€ about/            # Company story and /about/team
â”œâ”€â”€ products/         # Product overview and eleven product pages
â”œâ”€â”€ partners/         # Full manufacturer directory
â”œâ”€â”€ contact/          # Contact details and Netlify enquiry form
â”œâ”€â”€ site/             # Shared editable content, templates and product/team data
â”œâ”€â”€ scripts/          # Static build and source checks
â””â”€â”€ assets/
    â”œâ”€â”€ css/style.css # Theme + layout (responsive)
    â”œâ”€â”€ js/main.js    # Navigation, theme, scroll reveal, customer marquee and enquiry prefill
    â””â”€â”€ img/logo.png  # Brand logo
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
- `site/content/`: company story and customer marquee. Brand introductions and product families live in `site/data.json`.
- `site/partials/contact-form.html`: the original Netlify form, rendered once inside the footer of each page.
- Manufacturer cards and category-logo rows are generated from the same `brands` records in `site/data.json`. Category association URLs preserve the existing manufacturer destinations.
- `site/legacy/`: original brand content retained for reference; the shared brand template renders the current portfolios.
- `assets/css/pages.css`: responsive multi-page layouts layered over the existing design system.

The build writes the homepage, About, Team, the category-based Products portfolio, eleven product pages,
the existing brand pages and thank-you page. It also updates Netlify `_redirects`,
`sitemap.xml` and `robots.txt`. Both Products entrypoints remain identical.

### Replacing the hero placeholder

Add your photograph under `assets/img/`, set `hero_image` in `site/data.json` to its
root-relative path (for example `/assets/img/home-hero.jpg`), set `hero_image_alt`,
and run the build. An empty `hero_image` uses `assets/img/hero-placeholder.svg`.
The homepage now defaults to a product slideshow using `hero_slides`, an ordered array
of product slugs referencing the existing catalogue photos. Set `hero_image` to use a
single photograph instead. With both `hero_image` and `hero_slides` empty, the abstract
placeholder is restored. The container dimensions stay fixed and images use
`object-fit: cover`. Slides fade every five seconds, preload the next photo, pause while
the document is hidden, and stay static for reduced-motion visitors. Click/tap the image to pause or resume, preserving its remaining timer. Previous/next
arrows reset the timer without changing playback state. The image area is a native
keyboard-accessible button with an accessible playback label and pressed state.

The Products introduction uses a desktop two-column layout, with the brochure CTA
vertically centred to the right and stacked underneath on mobile. It links directly to the existing brochure configured in
`brochure`: `/assets/img/CGI Brochure 2023.pdf` (URL-encoded when rendered).

### IMAGE product photography

The IMAGE page lives at `/brands/image`; the old `/image-brand` URLs remain compatible.
All four brand pages use `site/partials/brand-hero.html` and the same card renderer.
Their data is configured in `brand_portfolios` in `site/data.json`. Existing catalogue
entries are referenced by `product_slug` or `category_item`, rather than copied.
The IMAGE hero now uses its existing logo rather than a photograph of a product from
another manufacturer. IMAGE includes only the five named blanket/underlay products
and Anti Set-Off Spray Powder. Flatbed Plotter belongs to Macstar; Cutting Rules and
Creasing Rules belong to Sigma. Creasing Matrix remains in the overall catalogue
without a manufacturer assignment.

Six cards have labelled placeholders because their specific photographs are unavailable:
Image Sunrise, Image Print Master Blue, Print Master Green, Web Master Green,
Underlay Blankets and Anti Set-Off Spray Powder. To replace one, add its verified photo
under `assets/img/` and set `image` on the corresponding brand family product reference
to the filename relative to that folder, then rebuild. Images use `object-fit: contain`.
Manufacturer logo sizing preserves aspect ratios; Macstar uses the actual available
`assets/img/Macstar.png` (no `mastar.jpg` exists).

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

### Brand portfolios

Canonical routes are `/brands/image`, `/brands/sigma`, `/brands/macstar` and
`/brands/b4p`. The original `/{brand}-brand` paths and flat HTML aliases remain
compatible, with Netlify redirects to the canonical URLs.

Sigma's three rules reference existing die-making catalogue records and the shared
`Cutting/creasing rules.png` product-family photo. Macstar's Plotter A Series and
Plotter G Series have placeholders, since the generic Flatbed Plotter photo does not
identify either series. B4P reuses `AWC.png`, `Bar.png` and `Cutting Sticks.png` for
Autowash Cloth, Blanket Bars and Cutting Sticks; Ink Duct Foil, Tesamol Tape,
Protective Foil and Wash Cloth (Dry/Wet) have labelled placeholders. The two wash
cloth products remain distinct records.

Category records contain manufacturer ownership and image/product references;
brand family lists reference those same category records. The builder rejects a
brand/category ownership mismatch. Add future verified photos via an `image`
filename on the brand family reference without duplicating catalogue products.
