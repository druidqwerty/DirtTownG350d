"""Workshop cover + comparison sheet from the packed-vehicle renders. Windows fonts."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / 'preview'
OUT = ROOT / 'workshop'
GALLERY = OUT / 'gallery'
GALLERY.mkdir(exist_ok=True, parents=True)
INK = '#101e22'
PANEL = '#203237'
PAPER = '#f8f5e9'
MUTED = '#c7d0cf'
GOLD = '#ffbe4d'


def display(width, height):
    poster = Image.new('RGB', (width, height))
    poster.paste(INK, (0, 0, width, height))
    draw = ImageDraw.Draw(poster)

    def text(x, y, s, size, colour=PAPER, font='arialbd', anchor='lm'):
        label = ImageFont.truetype('C:/Windows/Fonts/' + font + '.ttf', size)
        draw.text((x, y), s, colour, font=label, anchor=anchor)

    return poster, draw, text


def picture(name):
    return Image.open(PREVIEW / (name + '.png')).convert('RGB')


def save_jpeg_under_limit(image: Image.Image, path: Path, limit: int = 1000000):
    for q in (93, 90, 86, 82, 76):
        image.save(path, quality=q, subsampling=0 if q >= 86 else 1, optimize=True)
        if path.stat().st_size < limit:
            return
    raise AssertionError(f'{path} exceeded {limit} bytes ({path.stat().st_size})')


def cover():
    poster, d, text = display(960, 960)
    # Header bar (0..137)
    text(30, 60, 'G 350 d', 78, font='ariblk')
    text(930, 47, 'EXPEDITION PACK', 40, anchor='rm')
    text(930, 94, 'STATION WAGON 4.5   /   W464', 24, GOLD, 'consolab', 'rm')
    d.rectangle((0, 133, 960, 137), fill=GOLD)

    # Hero card: 6x6 Recovery Crane (960 x 532 total: 496 image + 36 caption)
    hero_src = 'crane-front' if (PREVIEW / 'crane-front.png').exists() else 'front'
    hero = ImageOps.fit(
        picture(hero_src), (960, 496), method=Image.Resampling.LANCZOS, centering=(0.50, 0.50)
    )
    poster.paste(hero, (0, 138))
    d.rectangle((0, 634, 960, 670), fill=PANEL)
    text(26, 652, '6×6  /  RECOVERY CRANE', 24, GOLD)
    text(934, 652, 'HYDRAULIC KMU  ·  OUTRIGGERS  ·  DECK', 16, MUTED, 'consolab', 'rm')

    # Bottom 4-up row: remaining 4 vehicles (4 x 237 + 3 x 4 = 960 px wide)
    fleet = [
        ('front', '4×4', 'WAGON', '#b4c79c'),
        ('lift-front', '4×4', 'HIGH TRAIL', '#e9be7a'),
        ('tracks-front', 'TRACKS', 'SNOWCAT', '#85c8e8'),
        ('six-front', '6×6', 'EXPEDITION', '#fb8c66'),
    ]
    tile_w, img_h, cap_h, gap = 237, 174, 46, 4
    row_y = 674
    for i, (src, kind, label, shade) in enumerate(fleet):
        x = i * (tile_w + gap)
        view = ImageOps.fit(
            picture(src), (tile_w, img_h), method=Image.Resampling.LANCZOS, centering=(0.50, 0.52)
        )
        poster.paste(view, (x, row_y))
        d.rectangle((x, row_y + img_h, x + tile_w - 1, row_y + img_h + cap_h - 1), fill=PANEL)
        text(x + tile_w // 2, row_y + img_h + 14, kind, 13, MUTED, 'consolab', 'mm')
        text(x + tile_w // 2, row_y + img_h + 33, label, 18, shade, 'arialbd', 'mm')

    # Footer bar (898..960)
    d.rectangle((0, 896, 960, 898), fill='#2c444a')
    text(32, 928, 'HQ HITCH', 29, GOLD)
    text(480, 928, 'FIVE VEHICLES', 28, PAPER, 'consolab', 'mm')
    text(930, 928, '30 m WINCH', 29, GOLD, anchor='rm')

    cover_path = OUT / 'preview.png'
    poster.save(cover_path, optimize=True)
    if cover_path.stat().st_size >= 1000000:
        poster.quantize(colors=256).save(cover_path, optimize=True)
    assert cover_path.stat().st_size < 1000000
    poster.save(PREVIEW / 'fleet.jpg', quality=94, subsampling=0, optimize=True)


def gallery():
    # Keep original slots 1..8 and append v1.2.0 crane / cabin / open / night shots.
    crane_work_src = 'crane-work' if (PREVIEW / 'crane-work.png').exists() else 'crane-rear'
    shots = [
        ('1-front', 'front'),
        ('2-rear', 'rear'),
        ('3-grille', 'grille'),
        ('4-lift', 'lift-front'),
        ('5-tracks', 'tracks-front'),
        ('6-six', 'six-front'),
        ('7-tandem', 'six-rear'),
        ('8-optics', 'lamps'),
        ('9-crane', 'crane-front'),
        ('10-crane-work', crane_work_src),
        ('11-cabin', 'cabin'),
        ('12-open', 'open'),
        ('13-night', 'night'),
    ]
    for file, src in shots:
        save_jpeg_under_limit(picture(src), GALLERY / (file + '.jpg'))


if __name__ == '__main__':
    cover()
    gallery()
