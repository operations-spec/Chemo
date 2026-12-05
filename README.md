# Chemo Graphic International

Marketing website for **Chemo Graphic International** â€” a supplier of world-class print
consumables, press room chemistry, printing blankets and machinery for the graphic arts,
commercial, security and currency printing industries.

Inspired by the layout/content of [moneda-tech.com](http://moneda-tech.com) and
[chemo.in](https://chemo.in), rebuilt with a **black / dark-grey + gold** theme
(brand gold `#D2AE6D`, sampled from the logo).

## Structure

```
index.html                 Generated homepage
about/                     Company story and team
products/                  Product overview and thirteen product pages
brands/                    IMAGE, Sigma, Macstar and B4P portfolios
thank-you.html             Netlify form confirmation
site/                      Editable data, content and shared templates
scripts/                   Builder and validation checks
assets/css/style.css       Single shared stylesheet
assets/js/theme.js         Restore theme before first paint
assets/js/main.js          Navigation, marquees, slideshows and enquiries
assets/img/                Original artwork and product photography
```

Static HTML site, built with Python's standard library. Fonts (Cormorant Garamond + Jost)
and Font Awesome icons are loaded from CDNs. No JavaScript framework or package installation is needed.

## Editing and building the multi-page site

Edit the shared source files, then regenerate the checked-in HTML:

```bash
python scripts/build_site.py
```

- `site/data.json`: products, four portfolio categories, manufacturers, canonical domain and hero image configuration.
- `site/partials/`: shared header and footer.
- `site/content/`: company story and customer marquee. Brand introductions and product families live in `site/data.json`.
- `site/partials/contact-form.html`: the original Netlify form, rendered once inside the footer of each page.
- Manufacturer cards and category-logo rows are generated from the same `brands` records in `site/data.json`. Category association URLs preserve the existing manufacturer destinations.
- `assets/css/style.css`: shared theme, responsive layouts and components in one stylesheet.

The build writes the homepage, About, Team, the category-based Products portfolio, thirteen product pages,
the existing brand pages and thank-you page. It also updates Netlify `_redirects`,
`sitemap.xml` and `robots.txt`. Each route has one canonical HTML file. `/products` uses `products/index.html`.

### Replacing the hero placeholder

Add your photograph under `assets/img/`, set `hero_image` in `site/data.json` to its
root-relative path (for example `/assets/img/home-hero.jpg`), set `hero_image_alt`,
and run the build. An empty `hero_image` uses the configured slideshow.
The homepage slideshow and Product Range cards share `HOME_PRODUCTS`, derived from
`products` in `site/data.json` (records with `show_on_homepage: false` are excluded).
No brand-gallery or category-only photos are appended. Each product's `catalogue_anchor`
links its homepage card to `/products/#...`; matching category item `anchor` values
identify individual entries, while Printing Blankets uses its existing category ID.
The shared list includes Anti Set-Off Spray Powder. Set `hero_image` for a single
photograph override. Container dimensions stay fixed and images use
`object-fit: cover`. Slides advance every three seconds with a 260 ms fade, preload adjacent photos, pause while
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
IMAGE includes its five blanket/underlay products, Creasing Matrix and Anti Set-Off
Spray Powder. Flatbed Plotter belongs to Macstar; Cutting Rules and Creasing Rules
belong to Sigma. Product photographs live in their original brand folders:

| Product | Path relative to `assets/img/` |
| --- | --- |
| Image Sunrise | `Image/Sunrise.png` |
| Image Print Master Blue | `Image/PMBL.png` |
| Print Master Green and Web Master Green | `Image/PMGR.png` (shared intentionally) |
| Underlay Blankets | `Image/Underlay.png` |
| Creasing Matrix | `Image/creasing matrix.jpeg` |
| Anti Set-Off Spray Powder | `Image/Anti Setoff.png` |
| Creasing Rules | `Sigma/creasing rules.png` |
| Cutting Rules | `Sigma/Cutting rule.png` |
| Plotter A Series | `Macstar/Plotter A.png` |
| Plotter G Series | `Macstar/Plotter G.png` |
| Tesamol Tape | `B4p/Tessamol.png` (actual file spelling) |

Ink Duct Foil uses `B4p/Ink Duct Foil.png` and replaces Protective Foil in B4P.
Future verified photos can be configured via `image` on a category record or brand
family reference, relative to `assets/img/`, then rebuilt. Product cards use `object-fit: contain`.
Macstar uses the actual available `assets/img/Macstar.png` (no `mastar.jpg` exists).
Its brand hero logo container is 200 x 140 px, or 170 x 120 px on small phones.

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
using `portrait-kirit` and `portrait-vivek` classes in `assets/css/style.css`.

## Run locally

```bash
cd chemo-graphic-international
python -m http.server 8123
# open http://127.0.0.1:8123/index.html
```

### Brand portfolios

Canonical routes are `/brands/image`, `/brands/sigma`, `/brands/macstar` and
`/brands/b4p`. The old `/{brand}-brand`, `/{brand}-brand.html` and `/{brand}-brand/index.html`
URLs redirect to canonical routes through Netlify rules. Their duplicate physical
HTML files have been removed. Use canonical routes with a local static server.

Sigma displays only Creasing Rules and Cutting Rules, each with its own photo.
The legacy Die-Cutting Rules record is retained outside the visible portfolio.
Macstar displays the separately photographed Plotter A and Plotter G Series.
B4P has Autowash Cloth (Dry/Wet), Blanket Bars, Cutting Sticks, Tesamol Tape and
Ink Duct Foil. Protective Foil has been replaced, with no duplicate category record. Autowash Cloth
(Dry/Wet) is a single product, with no separate Wash Cloth entry.

Category records contain manufacturer ownership and image/product references;
brand family lists reference those same category records. The builder rejects a
brand/category ownership mismatch. Add future verified photos via an `image`
filename on the brand family reference without duplicating catalogue products.

### Brand identity and product enquiries

Brand hero logo images have transparent CSS backgrounds, no tile borders/shadows,
and a shared heading scale. The Macstar, Sigma and B4P PNG files already contain
transparency. All IMAGE logo placements use the supplied
`assets/img/image-logo-transparent.png`. The original JPEG is retained.


Homepage slideshow captions use larger white text directly on each photograph,
with a subtle shadow and no caption badge or background.

`prefillProductEnquiry()` in `assets/js/main.js` fills the shared form's Product of
interest and Message when a `data-enquiry-product` link is clicked, or a `product`
query parameter is present. The message uses the supplied greeting and exact product
name, assigned via textarea `.value`. Name, email and company are left untouched.
Contact navigation does not create or replace a product message. Visitors can edit
the message and submit through the existing Netlify form.

### Shared product slideshows and themes

Homepage and brand heroes use the same slideshow renderer and controller. Each
brand slideshow resolves photos and names from its product-family records; changing
a card photo updates that brand's slideshow as well. Both Print Master Green and
Web Master Green remain separate slides with the approved shared PMGR photograph.
The homepage slideshow uses exactly the same records as the homepage Product Range.
Unreferenced brand photographs are not added to it.

Brand identity headings contain only the logo image, with the actual brand name
in its accessible alternative text, breadcrumbs and page metadata. The transparent
IMAGE PNG is shared by its brand hero, homepage partner card and category logo rows. Brand image frames and cards use the active theme's surface/text variables; slideshow captions overlay the image at the top-left. Homepage customer cards
also use dark surfaces and light names in dark mode; their dimensions and scrolling
behaviour are unchanged.

### Canonical files and cleanup

The builder writes exactly one HTML file per route: `brands/image/index.html`,
`brands/sigma/index.html`, `brands/macstar/index.html`, `brands/b4p/index.html`,
`products/index.html` and the other canonical pages. It does not generate legacy
flat-file or old brand-directory copies. `_redirects` preserves the old public URLs,
including `/products.html`. The two unused `site/legacy` templates were removed.

Both active stylesheets were consolidated into `assets/css/style.css` in their
original cascade order. Rules for retired hero layouts, product marquees, statistics
and old brand pages were removed. Current source data, shared templates, build/check
scripts, original images and brochures remain. The two JavaScript files have separate
purposes: `theme.js` must run before styles paint; `main.js` handles interactions.

Slideshow navigation uses 44 px SVG arrow buttons grouped at the lower right,
keyboard focus indicators and theme-aware colours. Rapid clicks update a target
index, so repeated presses do not collapse into one pending image request. New photos
are decoded asynchronously before display, with neighbouring slides preloaded.

### Maintaining the team directory

Edit `site/data/team.json`. Its `teamMembers` array is fetched at `/site/data/team.json`
on every Team page load with caching disabled. Add a member object with a unique `id`,
`name`, `designation`, root-relative `photo` path, `enabled: true` and numeric `order`.
Change `designation` to update a role, or `photo` to replace a portrait. Keep filenames
and folder case exact. Missing/failed photos show initials. Set `enabled: false` to hide
someone, and use smaller `order` numbers to list them first. Missing designations are
omitted; missing order sorts last. No HTML/CSS/JavaScript edits or HTML rebuild are needed
for member changes. Upload the updated JSON and photo with the normal site publication;
local edits cannot change an already published Netlify site until uploaded.

### Office QR and Conti MBB

The supplied `assets/img/Chemo Map.png` is a valid QR code and is reused unchanged.
Its decoded destination is
`https://maps.google.com/maps?ll=19.137379,72.853657&z=15&t=m&hl=en-US&gl=US&mapclient=embed&cid=8531882542605945537`.
The former footer map embed's Google response identified the same CID as CHEMO GRAPHIC
INTERNATIONAL at High Tech Industrial Centre, Jogeshwari East. The footer location block
contains the QR, SCAN FOR DIRECTIONS and supporting text alongside the Google Maps
preview; the contact address remains in Get in Touch. The QR is clickable and has a white quiet border in both themes.

Conti MBB has one product record in `site/data.json`, referenced from the blanket
category by `product_slug`. Its catalogue anchor is `conti-mbb-kba-genius`.
The supplied `assets/img/Conti MBB.png` is shared by its homepage card, slideshow,
main catalogue thumbnail and detail page. Update the product record's `image` field to replace that photograph.

### Homepage Product Range and staff cards

The homepage uses thirteen equal-width ivory cards, five per row on large desktops,
three on tablets, two on wider phones, and one below 480px. Incomplete rows are centred
without growing the last card. Every photograph uses 4:3 cover framing. Caption areas
use shared heights and serif names with a gold arrow. Dark mode uses the themed ivory
surface equivalent. Homepage destinations and the hero slideshow still share the same
product records, including `Conti MBB.png` and `Image/Anti Setoff.png`.

The Team page uses portrait cards in three/two/one columns. Its six initial members
have intentionally empty photo values: add each correctly identified portrait path to
`site/data/team.json` when available. Initials fill missing-photo frames. Kirit and Vivek
remain in Our Journey; their story content and photographs are independent of this
staff directory.
