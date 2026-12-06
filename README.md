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
products/                  Brand catalogue and legacy product redirects
brands/                    IMAGE, Sigma, Macstar, B4P and M3Z portfolios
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

The build writes the homepage, Know Us with its Team section, the Products-by-Brand browser, legacy product redirect stubs,
the existing brand pages and thank-you page. It also updates Netlify `_redirects`,
`sitemap.xml` and `robots.txt`. Each route has one canonical HTML file. `/products` uses `products/index.html`.

### Replacing the hero placeholder

Add your photograph under `assets/img/`, set `hero_image` in `site/data.json` to its
root-relative path (for example `/assets/img/home-hero.jpg`), set `hero_image_alt`,
and run the build. An empty `hero_image` uses the configured slideshow.
The homepage cards use `homepage_products()`, resolving `homepage_product_ids` from
existing catalogue records in `site/data.json`, including Ejection Rubber and Roller Maintenance Products.
Flatbed Plotter is immediately before Creasing Matrix. Each `catalogue_anchor` links a
card directly to the shared enquiry form using its stable product ID.

The hero uses `consolidated_product_slides()`: active root products, visible category
items and groups, and active brand-family products. Stable product IDs deduplicate
placements rather than filenames; two distinct green blankets remain separate even
though they share `PMGR.png`. Category links to an existing `product_slug` share that
product identity unless an explicit separate ID represents a distinct product.
The homepage hero includes only records with product photographs; entries without photos
remain in the catalogue but are excluded from that slideshow. New photographed data entries
join after the next build. Use `enabled: false` or `published: false` to omit an ID.
Set `hero_image` for a single photograph override. Images use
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

### Contact form processing and email delivery

Netlify Forms is the only submission processor. The shared static form is named
`contact`, uses POST, includes `data-netlify="true"`, the `bot-field` honeypot,
and hidden `form-name=contact`. All fields, including the product-specific message,
are included in submissions. No SMTP service, function, or email API is configured.

`assets/js/contact-form.js` sends URL-encoded data to `/`, prevents concurrent
submissions, shows a loading state, checks the HTTP response, and navigates to the
existing `/thank-you.html` only after a successful response. Errors keep all field
values and offer a retry. Without JavaScript the original native Netlify form POST
and success destination remain available. A successful HTTP response is not proof
that a notification email reached its recipient.

`netlify.toml` now defines the build command and `publish = "."`, matching this
repository's generated static output. The build runs the source checks before
publishing; `thank-you.html`, `_redirects`, and every static `contact` form must be
present in that directory. Do not change publish to `public/`: it contains portraits,
not the generated website. No deployment has been performed as part of this fix.

Read-only production audit on 6 December 2026: GET `/`, `/products/`, and
`/thank-you.html` all returned HTTP 200 from Netlify. The live form retained its
`data-netlify` attribute. Netlify documents stripping this attribute when form
detection processes the HTML. That is evidence of a likely form-detection or
post-processing problem, not a confirmed missing Thank You file. The reported
post-submit 404 could instead be the unhandled POST to the form's action. No live
submission was sent, and dashboard settings, recorded submissions, notification
recipients, and inbox delivery could not be inspected without authenticated access.

The site owner must verify in Netlify:

1. Build settings use the repository root and the checked-in `netlify.toml`.
2. **Forms > Enable form detection** is enabled. Deploy the updated build afterward,
   then confirm the `contact` form appears and the deploy log reports its fields.
3. Review `contact` submissions, including spam, to distinguish ingestion failures
   from notification failures. Check Forms usage limits if submissions are blocked.
4. Under **Forms > Submission notifications**, configure an email notification for
   `contact` using the intended recipient. No recipient has been invented or set in
   source. Netlify requires an active team member or a confirmed external recipient;
   external-recipient confirmation availability varies by team. Pending recipients
   do not receive notifications until confirmation is completed.
5. After owner-approved live testing, verify a submission is recorded and the email
   arrives in the actual inbox (also check spam/quarantine). Local simulated POSTs
   and a Thank You page alone cannot establish email delivery.

References: [Forms setup](https://docs.netlify.com/manage/forms/setup/),
[email notifications](https://docs.netlify.com/manage/forms/notifications/), and
[build configuration](https://docs.netlify.com/build/configure-builds/overview/).

Partners lives only at `/#partners`. Contact links target `#site-footer` on the
current page. There are no standalone Partners or Contact pages. Product links
open the shared enquiry form and prefill Product of interest; individual detail pages are retired.
The header contains Home, Know Us (direct to `/about`),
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

`openProductEnquiry(productId)` in `assets/js/main.js` is the shared handler for
individual product links on the homepage, Products accordion, and all brand pages.
The builder derives `productEnquiryData` from the existing catalogue and brand
records, embeds the same ID-to-name lookup on every page, and renders
`data-enquiry-id` links. This generated projection is not a separately edited data
source. Product names, photographs and manufacturer associations remain in
`site/data.json`.

Ordinary clicks prefill the current page's shared form, scroll to it, and record
`productId` in the URL so reloads retain context. Modified clicks and fresh visits
use `/products/?productId=...#contactForm`. Legacy `product` name parameters remain
supported. Unknown IDs do not resolve to unrelated products. No click auto-submits;
Name, Email and Company remain editable and untouched. Existing Netlify submission
validation/loading/error handling is preserved.

All 13 old `/products/<slug>` routes are redirect-only HTML files, with matching
Netlify rules for trailing slashes and `index.html`. Root-level `/<slug>` aliases
(including `/underpacking/` and `/litho-perf/`) also redirect on Netlify. These
redirects preserve each actual product ID; they are excluded from sitemap and
product-page discovery listings. Keep these small redirect stubs for bookmarks,
not individual detail-page content. Brand pages, View Brand, View More, and
accordion controls remain separate navigation actions.

### Shared product slideshows and themes

Homepage and brand heroes use the same slideshow renderer and controller. Each
brand slideshow resolves photos and names from its product-family records; changing
a card photo updates that brand's slideshow as well. Both Print Master Green and
Web Master Green remain separate slides with the approved shared PMGR photograph.
The homepage slideshow includes all active catalogue and brand products, deduplicated
by product ID. Unreferenced files in asset folders are not scanned or published.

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
on every Know Us page load with caching disabled, in its `/about#team` section. Add a member object with a unique `id`,
`name`, `designation`, root-relative `photo` path, `enabled: true` and numeric `order`.
Change `designation` to update a role, or `photo` to replace a portrait. Keep filenames
and folder case exact. Missing/failed photos show initials. Set `enabled: false` to hide
someone, and use smaller `order` numbers to list them first. Missing designations are
omitted; missing order sorts last. No HTML/CSS/JavaScript edits or HTML rebuild are needed
for member changes. Upload the updated JSON and photo with the normal site publication;
local edits cannot change an already published Netlify site until uploaded.

Each member's `supportAreas` array controls the informational icons below their
designation, for example `["product-knowledge", "product-support"]`. Use one or
multiple IDs, including any combination of the available areas. The ordered top-level `supportAreas` configuration
is the single source for both the card icons and Support Areas Index:
`product-knowledge` (PK.png), `application-knowhow` (AK.png), `product-support`
(PS.png), `client-development` (CD.png), `accounts` (AC.png), `customer-support`
(CS.png), and `logistics` (LG.png). Unknown or duplicate assignments are
ignored; empty assignments show no icon row. These public support indicators do
not affect permissions or job designations.

### Office QR and Conti MBB

The supplied `assets/img/Chemo Map.png` is a valid QR code and is reused unchanged.
Its decoded destination is
`https://maps.google.com/maps?ll=19.137379,72.853657&z=15&t=m&hl=en-US&gl=US&mapclient=embed&cid=8531882542605945537`.
The former footer map embed's Google response identified the same CID as CHEMO GRAPHIC
INTERNATIONAL at High Tech Industrial Centre, Jogeshwari East. The footer location block
contains the QR, SCAN FOR DIRECTIONS and supporting text alongside the Google Maps preview; the contact address remains in Get in Touch. The QR is clickable and has a white quiet border in both themes.

Conti MBB has one product record in `site/data.json`, referenced from the blanket
category by `product_slug`. Its catalogue anchor is `conti-mbb-kba-genius`.
The supplied `assets/img/Conti MBB.png` is shared by its homepage card, slideshow,
homepage and catalogue photograph. Individual product-detail pages are retired. Update the product record's `image` field to replace that photograph.

### Homepage Product Range and staff cards

The homepage uses fifteen equal-width ivory cards, five per row on large desktops,
three on tablets, two on wider phones, and one below 480px. Incomplete rows are centred
without growing the last card. Every photograph uses 4:3 cover framing. Caption areas
use shared heights and serif names with a gold arrow. Dark mode uses the themed ivory
surface equivalent. Homepage destinations use stable catalogue anchors. The full-portfolio
hero also includes brand-only records, while sharing root photos such as `Conti MBB.png`.

The team section uses portrait cards in three/two/one columns. Its six initial members
have intentionally empty photo values: add each correctly identified portrait path to
`site/data/team.json` when available. Initials fill missing-photo frames. Kirit and Vivek
remain in Our Journey; their story content and photographs are independent of this
staff directory.

### Current catalogue and Know Us updates

Ejection Rubber uses `Image/Ejection Rubber.png`, is associated with IMAGE, and sits
beside Creasing Matrix in its Creasing Matrix & Accessories family. Roller Maintenance
Products uses `Roller maintainance products.png` and groups the existing Blanket & Roller
Washes and Maintenance Solutions entries under Press Room Consumables. These products
are not copied into separate records for the slideshow.

EGGEN is displayed as Eggen - OEM Approved and links to
`https://www.eggen.de/sheetfed-offset.html`. POLICROM uses `Policrom.jpg` and links to
`https://policrom.it/en/products/calibrated-pet/`, with no inferred product association.

The six-member JSON directory is directly after Our Journey on `/about#team`. Portrait
frames are 96 x 120 px, above each member's name and designation, in three/two/one-column
cards. Existing leadership story and photographs remain independent of employee data.
`/about/team`, `/about/team/` and `/about/team/index.html` redirect to `/about#team` through
Netlify 301 rules. A redirect-only HTML file supports ordinary local static servers too;
the old route is not a separate content page or sitemap entry.

### Products by Brand

`/products` renders one compact article box per `brands` record. The builder's
`brand_browser_data()` resolves existing brand-family references and canonical category/
root-product manufacturer associations. Brand descriptions, display labels, group labels
and optional group order live on each brand record in `site/data.json`; product records
are not duplicated in a separate UI array. Adding a canonical product association updates
its brand section on the next build. Shared product IDs prevent repeated products within
a brand.

`assets/js/brand-browser.js` uses one `activeBrandId` to keep one brand expanded. Boxes
never move, change grid columns or get reinserted into the DOM. Each panel expands vertically
below its own header; header and chevron buttons share aria-expanded/aria-controls state.
Keyboard activation, separate Collapse controls and reduced motion are supported. Product
entries are text-only rows; photographs remain in the catalogue data for other pages.
Category buttons reveal/hide products independently. Longer categories preview two products
(three for IMAGE Blankets & Underlay), with View More linking to the existing full listing.
View Brand is always visible in the header beside a separate 44px chevron button and remains
a normal link to the configured internal page or official external website. External
links use new tabs and noopener/noreferrer. No modal or new brand route was added.

Browse by Brand is the sole Products browsing interface. Existing category/hash
bookmarks remain mapped to their brand boxes. Individual product entries instead
use the shared product-ID enquiry flow described above.

The supplied M-Tech examples, M-Pack Underpacking, M3Z Underpacking and Sava examples are
canonical category entries. Active Prime and Sava Privilege Topaz are additional verified
manufacturer products, allowing genuine two-product previews plus full-range links:
- https://www.moneda-tech.com/sheetfed-blankets
- https://www.continental-industry.com/global/en/products-solutions/elastomer-coating/printing-solutions/offset/sava

Sava uses the manufacturer's spelling, Privilege. No unrelated photographs or new technical
claims were added for these examples. Brands without confirmed product associations retain
their logo, official View Brand link and an enquiry action; the UI does not infer products
from a manufacturer logo merely appearing in a category.

The previous accordion moved the selected element to its row start and applied a full-row
grid span. Those operations have been removed. Switching brands now changes only selection,
ARIA state, visibility and vertical panel height; the original manufacturer order and each
box's horizontal grid position stay fixed. Header actions wrap naturally in narrow boxes.

### Confirmed manufacturer ranges

The shared catalogue associates Strip Plate with Strip Plate, Spot Coating Plate and
Coating Blanket; Pavan with Superpack Underpacking Material; Eggen with Pressroom Chemicals;
Thompson-Boyd with Litho Perf; Viskovita with Sponges; Ohden with Anti-Marking Film; O.R.M.A.G.
with Spray Powder; and Policrom with Polipack AA (Adhesive) and Polipack WA (Non-Adhesive).
Eggen's former underpacking-paper association was removed. IMAGE's separately branded
Anti Set-Off Spray Powder remains an IMAGE product. No unrelated photographs were assigned
to the new named ranges; expanded brand panels remain text-only.

### marks.3zet / M3Z internal portfolio

`/brands/m3z/` uses the shared brand hero, product-family cards, navigation and footer.
The marks.3zet manufacturer and category association now point internally, replacing
its discontinued external destination. Other manufacturer destinations are unchanged.
The existing `/assets/img/M3z.jpg` logo is retained. No M3Z-specific product photo is
configured, so the hero and product card use the existing clean placeholder treatment.
No generic underpacking photo has been attributed to M3Z.

The existing `m3z-underpacking` category record retains its ID, anchor, and marks.3zet
ownership. Its requested name is now `M3Z Calibrated Underpacking Paper`, with the
supplied short description. The M3Z brand family references that same category record;
no duplicate product is added. Product clicks use the shared ID-based enquiry handler
and prefill the exact product name without opening an individual detail page.
