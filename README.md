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
thank-you.html             Legacy confirmation page
site/                      Editable data, content and shared templates
scripts/                   Builder and validation checks
assets/css/style.css       Single shared stylesheet
assets/js/theme.js         Restore theme before first paint
assets/js/main.js          Navigation, marquees, slideshows and enquiries
assets/img/                Original artwork and product photography
```

Static HTML site, built with Python's standard library. Cormorant Garamond, Jost,
and the Font Awesome 6.5.1 icon subsets are served locally. Their licenses are in
`assets/licenses/`. The production build requires no frontend packages.

## Editing and building the multi-page site

Edit the shared source files, then regenerate the checked-in HTML:

```bash
python scripts/build_site.py
```

- `site/data.json`: products, four portfolio categories, manufacturers, canonical domain and hero image configuration.
- `site/partials/`: shared header and footer.
- `site/content/`: company story and customer marquee. Brand introductions and product families live in `site/data.json`.
- `site/partials/contact-form.html`: the shared Formspree form, rendered once inside the footer of each page.
- Manufacturer cards and category-logo rows are generated from the same `brands` records in `site/data.json`. Category association URLs preserve the existing manufacturer destinations.
- `assets/css/style.css`: shared theme, responsive layouts and components in one stylesheet.

The build writes the homepage, Know Us with its Team section, the Products-by-Brand browser, legacy product redirect stubs,
the existing brand pages and thank-you page. It also updates Cloudflare `_redirects`,
`sitemap.xml` and `robots.txt`. Each route has one canonical HTML file. `/products` uses `products/index.html`.

### Cloudflare Workers

The production site is `https://cg-int.online`. The repository configuration in
`wrangler.jsonc` targets the existing `chemo-home` Worker, serves static assets from
the repository root, and runs:

```bash
python3 scripts/build_site.py && python3 scripts/check_site.py
```

In Cloudflare, open **Workers & Pages → chemo-home → Settings → Build**.
Leave **Build command** blank and set **Deploy command** to `npx wrangler deploy`.
Use the repository root as **Root directory** and `main` as **Production branch**.
Wrangler then runs the repository build command once before packaging. Apply the
same rule to any preview command that invokes Wrangler. The Git connection, custom
domain, and preview enablement are managed in Cloudflare.
Keep `_redirects` for old URLs and `_headers` for immutable, fingerprinted media and
fonts. HTML, CSS, JavaScript and unversioned data use Cloudflare's default revalidation.
The former Netlify configuration was removed during the migration.

For new or replaced photographs, keep the original asset and optionally regenerate
the responsive WebP variants locally:

```bash
python scripts/build_site.py
python scripts/optimize_images.py
python scripts/build_site.py
python scripts/check_site.py
```

The optimization command requires Pillow. Deployments use the checked-in variants
and manifest, so the Cloudflare build does not need Pillow or an external image service.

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
| A Series | `Macstar/Plotter A.png` |
| G Series | `Macstar/Plotter G.png` |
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
shared navigation, headings and the preserved catalogue content, including the
shared Formspree endpoint and field names.

### Technical data sheets

Store approved product PDFs under `assets/Tds/` and register them in
`site/data/tds.json` with `productId`, `brandId`, `tdsAvailable`, `file`,
`displayName`, and `fileType` (`application/pdf`). Use the existing product ID
and the root-relative path to the actual PDF. For an approved external TDS
destination, use an HTTPS `url` instead of `file` and set `fileType` to
`application/pdf` or `text/html`. Partner sheets must match the approved
product and brand pairs in the build script. Rebuild and validate the site after
updating the registry.

### Contact form processing and email delivery

The shared footer form posts directly to `https://formspree.io/f/xyejypyk`.
It sends `name`, `email`, `company`, `message`, optional product context and a
hidden `_gotcha` honeypot. Formspree uses the visitor's `email` for Reply-To.

The shared `assets/js/contact-form.js` handler preserves the existing layout
and status element without a third-party script dependency. It prevents
concurrent submissions, shows a loading state, and displays inline confirmation
after Formspree returns a successful JSON response. Failed submissions retain
the entered values. With JavaScript disabled, the native form posts directly
to Formspree. The legacy `/thank-you.html` page is independent of submission.

Cloudflare serves the static site.
Formspree is the only submission processor.

In the Formspree dashboard, verify that the form's Email action or Target Email
points to the intended verified recipient. If a domain restriction is enabled,
confirm the production host is allowed. Once the updated site is published,
send one real enquiry and verify both its dashboard entry and the notification
in the recipient's inbox. Local simulated responses verify the form behaviour
only.

See [Formspree email settings](https://help.formspree.io/articles/form-and-project-settings/changing-a-form-email-address/)
and [domain restrictions](https://help.formspree.io/articles/form-and-project-settings/restrict-to-domain/).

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
URLs redirect to canonical routes through Cloudflare's `_redirects`. Their duplicate physical
HTML files have been removed. Use canonical routes with a local static server.

Sigma displays only Creasing Rules and Cutting Rules, each with its own photo.
The legacy Die-Cutting Rules record is retained outside the visible portfolio.
Macstar displays the separately photographed A Series and G Series.
B4P has Autowash Cloth (Dry/Wet), Aluminium, Steel & Special Blanket Bars, Cutting Sticks, Tesamol Tape and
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
Name, Email and Company remain editable and untouched. Formspree receives the same message shown in the form.

All 13 old `/products/<slug>` routes are redirect-only HTML files, with matching
Cloudflare rules for trailing slashes and `index.html`. Root-level `/<slug>` aliases
(including `/underpacking/` and `/litho-perf/`) also redirect through `_redirects`. These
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
on Know Us page loads with normal HTTP revalidation, in its `/about/#team` section. Add a member object with a unique `id`,
`name`, `designation`, root-relative `photo` path, `enabled: true` and numeric `order`.
Change `designation` to update a role, or `photo` to replace a portrait. Keep filenames
and folder case exact. Missing/failed photos show initials. Set `enabled: false` to hide
someone, and use smaller `order` numbers to list them first. Missing designations are
omitted; missing order sorts last. No HTML/CSS/JavaScript edits or HTML rebuild are needed
for member changes. Upload the updated JSON and photo with the normal site publication;
local edits appear in production after the Cloudflare deployment.

Each member's `supportAreas` array controls the labelled badges below their
designation, for example `["product-knowledge", "product-support"]`. Use one or
multiple IDs, including any combination of the available areas. The ordered top-level `supportAreas` configuration
supplies the full labels and icons:
`product-knowledge` (PK.png), `application-knowhow` (AK.png), `product-support`
(PS.png), `client-development` (CD.png), `accounts` (AC.png), `customer-support`
(CS.png), and `logistics` (LG.png). Unknown or duplicate assignments are
ignored; empty assignments show no badges. These public support indicators do
not affect permissions or job designations.

To publish staff contact details, fill in the optional `email` and `phone` fields
on the person's record in `teamMembers`. For the two Our Journey captions,
edit those fields under `leadershipContacts.kirit-bhuta` or
`leadershipContacts.vivek-bhuta` in the same JSON file. Leave either field empty
to omit its link. These values are visible to site visitors.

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
Cloudflare 301 rules. A redirect-only HTML file supports ordinary local static servers too;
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
