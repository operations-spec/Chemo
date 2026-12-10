"""Regenerate checked-in WebP variants and dimensions. Requires Pillow."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import quote, unquote

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'assets/optimized'
MANIFEST = ROOT / 'site/image-variants.json'
MEDIA = ('assets/img', 'public/images/about', 'company-testimonials/logos')


def main():
    team = json.loads((ROOT / 'site/data/team.json').read_text(encoding='utf-8-sig'))
    icons = {area['icon'].lstrip('/') for area in team['supportAreas'] if area.get('icon')}
    data = json.loads((ROOT / 'site/data.json').read_text(encoding='utf-8'))
    brand_logos = {brand['image'].lstrip('/') for brand in data['brands'] if brand.get('image')}
    # These references cover published slides, templates and runtime-fed galleries.
    inputs = list(ROOT.glob('**/index.html')) + list((ROOT / 'site').rglob('*.html'))
    inputs += [ROOT / 'site/data.json', ROOT / 'site/data/team.json',
               ROOT / 'company-testimonials/testimonials.json']
    references = '\n'.join(unquote(path.read_text(encoding='utf-8-sig')) for path in inputs
                           if '.git' not in path.parts and 'node_modules' not in path.parts).casefold()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    previous = json.loads(MANIFEST.read_text(encoding='utf-8')) if MANIFEST.exists() else {}
    manifest = {}
    for directory in MEDIA:
        for path in sorted((ROOT / directory).rglob('*')):
            if path.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp'}:
                continue
            relative = path.relative_to(ROOT).as_posix()
            if relative.casefold() not in references and path.name.casefold() not in references:
                continue
            with Image.open(path) as source:
                image = ImageOps.exif_transpose(source)
                width, height = image.size
                variants = []
                if path.stat().st_size >= 12000:
                    if relative in icons:
                        bounds = (64,)
                    elif relative in brand_logos or directory != 'assets/img':
                        bounds = (320, 640)
                    else:
                        bounds = (320, 640, 960, 1440)
                    transparent = 'A' in image.getbands() or 'transparency' in image.info
                    image = image.convert('RGBA' if transparent else 'RGB')
                    for bound in sorted({min(width, size) for size in bounds}):
                        sample = image.copy()
                        sample.thumbnail((bound, max(1, round(height * bound / width))), Image.Resampling.LANCZOS)
                        buffer = BytesIO()
                        sample.save(buffer, 'WEBP', quality=90 if relative in brand_logos else 84,
                                    method=6, lossless=transparent and relative not in brand_logos,
                                    icc_profile=source.info.get('icc_profile'))
                        payload = buffer.getvalue()
                        if len(payload) >= path.stat().st_size * .9:
                            continue
                        digest = sha256(payload).hexdigest()[:16]
                        stem = re.sub('[^a-z0-9]+', '-', path.stem.lower()).strip('-')
                        name = f'{stem}-{sample.width}-{digest}.webp'
                        (OUTPUT / name).write_bytes(payload)
                        variants.append(f'/assets/optimized/{name} {sample.width}w')
                    if variants and sample.width not in {int(entry.rsplit(' ', 1)[1][:-1]) for entry in variants}:
                        variants.append(f'/{quote(relative)} {width}w')
                manifest['/' + relative] = {'width': width, 'height': height, 'srcset': ', '.join(variants),
                                            'source_sha256': sha256(path.read_bytes()).hexdigest()}
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    current = {item.split(' ')[0] for record in manifest.values() for item in record['srcset'].split(', ') if item}
    for record in previous.values():
        for item in record['srcset'].split(', '):
            url = item.split(' ')[0]
            if url.startswith('/assets/optimized/') and url not in current:
                (OUTPUT / Path(url).name).unlink(missing_ok=True)
    print(f'Recorded {len(manifest)} source images and generated {len(list(OUTPUT.glob("*.webp")))} WebP files.')


if __name__ == '__main__':
    main()
