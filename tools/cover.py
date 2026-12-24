"""Render the Steam cover from preview/front.png. Requires Pillow and the listed Windows fonts."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
out = root / 'workshop'
out.mkdir(exist_ok=True)
raw = Image.open(root / 'preview/front.png').convert('RGB')
width = 960
poster = Image.new('RGB', (width, width))
poster.paste('#132120', (0, 0, width, width))
hero = raw.crop((102, 68, 1362, 989)).resize((width, 702), Image.Resampling.LANCZOS)
poster.paste(hero, (0, 169))
draw = ImageDraw.Draw(poster)
chalk = '#f2eedc'
amber = '#ffba48'


def text(x,y,words,font,size,fill=chalk,anchor='la'):
    draw.text((x,y),words,fill,font=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',size),anchor=anchor)


draw.rectangle((34,33,44,132),fill=amber)
text(65,80,'G 350 d','ariblk',90,anchor='lm')
text(922,60,'STATION WAGON 4.5','arialbd',43,anchor='rm')
text(922,115,'MERCEDES-BENZ   /   BR 464','consolab',28,amber,anchor='rm')
draw.rectangle((0,165,959,168), fill=amber)
text(34,916,'4×4','ariblk',43,amber,anchor='lm')
text(490,916,'HQ HITCH    /    30 m WINCH','arialbd',37,anchor='mm')
text(924,916,'54 kN','consolab',33,amber,anchor='rm')
poster.save(out/'preview.png',optimize=True)
if (out/'preview.png').stat().st_size>=1024*1024:
    poster.quantize(colors=256).save(out/'preview.png',optimize=True)
assert (out/'preview.png').stat().st_size < 1024*1024
