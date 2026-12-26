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
    # Header bar (0..108)
    text(28, 52, 'G 350 d', 66, font='ariblk')
    text(932, 38, 'EXPEDITION PACK', 36, anchor='rm')
    text(932, 78, 'EIGHT UNITS   /   STATION WAGON 4.5', 20, GOLD, 'consolab', 'rm')
    d.rectangle((0, 104, 960, 108), fill=GOLD)

    # Row 1: two wide hero showcase cards (2 x 478 + 4 gap = 960 px; 266 img + 36 cap = 302 px, y=112..414)
    heroes = [
        ('tipper-work', '6×6  /  HEAVY TIPPER', 'SOIL DUMP · TAILGATE', '#88c0e8'),
        ('plow-work', '4×4  /  UTILITY PLOW', '3-AXIS BLADE · GRADE HOLD', '#ffaa66'),
    ]
    for i, (src, title, sub, shade) in enumerate(heroes):
        x = i * 482
        view = ImageOps.fit(
            picture(src), (478, 266), method=Image.Resampling.LANCZOS, centering=(0.50, 0.50)
        )
        poster.paste(view, (x, 112))
        d.rectangle((x, 378, x + 477, 413), fill=PANEL)
        text(x + 16, 396, title, 20, shade, 'arialbd', 'lm')
        text(x + 462, 396, sub, 13, MUTED, 'consolab', 'rm')

    # Rows 2 & 3: remaining 6 units in crisp 2x3 widescreen cards (3 x 317 + 2 x 4 + 1 = 960 px)
    rows = [
        (418, [
            ('crane-work', '6×6', 'RECOVERY CRANE', GOLD),
            ('trailer-work', 'TRAILER', 'RAMP DECK', '#b9d8b2'),
            ('tracks-front', 'TRACKS', 'SNOWCAT', '#85c8e8'),
        ]),
        (648, [
            ('front', '4×4', 'STATION WAGON', '#b4c79c'),
            ('lift-front', '4×4', 'HIGH TRAIL', '#e9be7a'),
            ('six-front', '6×6', 'EXPEDITION', '#fb8c66'),
        ]),
    ]
    tile_w, img_h, cap_h, gap = 317, 184, 42, 4
    for row_y, items in rows:
        for i, (src, kind, label, shade) in enumerate(items):
            x = i * (tile_w + gap)
            w = 318 if i == 2 else tile_w
            view = ImageOps.fit(
                picture(src), (w, img_h), method=Image.Resampling.LANCZOS, centering=(0.50, 0.52)
            )
            poster.paste(view, (x, row_y))
            d.rectangle((x, row_y + img_h, x + w - 1, row_y + img_h + cap_h - 1), fill=PANEL)
            text(x + w // 2, row_y + img_h + 12, kind, 12, MUTED, 'consolab', 'mm')
            text(x + w // 2, row_y + img_h + 30, label, 18, shade, 'arialbd', 'mm')

    # Footer bar (878..960)
    d.rectangle((0, 878, 960, 880), fill='#2c444a')
    text(30, 920, 'HQ HITCH', 28, GOLD)
    text(480, 920, 'EIGHT UNITS · W464', 25, PAPER, 'consolab', 'mm')
    text(930, 920, '30 m WINCH', 28, GOLD, anchor='rm')

    cover_path = OUT / 'preview.png'
    poster.save(cover_path, optimize=True)
    if cover_path.stat().st_size >= 1000000:
        poster.quantize(colors=256).save(cover_path, optimize=True)
    assert cover_path.stat().st_size < 1000000
    poster.save(PREVIEW / 'fleet.jpg', quality=94, subsampling=0, optimize=True)


def gallery():
    # Keep original slots 1..13 and append v1.3.0 Tipper, Utility Plow & Expedition Ramp Trailer.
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
        ('14-tipper-work', 'tipper-work'),
        ('15-plow-work', 'plow-work'),
        ('16-trailer-work', 'trailer-work'),
    ]
    for file, src in shots:
        save_jpeg_under_limit(picture(src), GALLERY / (file + '.jpg'))


if __name__ == '__main__':
    cover()
    gallery()
