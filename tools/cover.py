"""Workshop cover + comparison sheet from the packed-vehicle renders. Windows fonts."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[1]
PREVIEW=ROOT/'preview'
OUT=ROOT/'workshop'
GALLERY=OUT/'gallery'
GALLERY.mkdir(exist_ok=True,parents=True)
INK='#101e22'; PAPER='#f8f5e9'; GOLD='#ffbe4d'


def display(width, height):
    poster=Image.new('RGB',(width,height)); poster.paste(INK,(0,0,width,height))
    draw=ImageDraw.Draw(poster)
    def text(x,y,s,size,colour=PAPER,font='arialbd',anchor='lm'):
        label=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',size)
        draw.text((x,y),s,colour,font=label,anchor=anchor)
    return poster,draw,text


def picture(name):
    return Image.open(PREVIEW/(name+'.png')).convert('RGB')


def cover():
    poster,d,text=display(960,960)
    text(30,60,'G 350 d',78,font='ariblk')
    text(930,47,'EXPEDITION PACK',40,anchor='rm')
    text(930,94,'STATION WAGON 4.5   /   W464',24,GOLD,'consolab','rm')
    d.rectangle((0,133,960,137),fill=GOLD)
    for i,(src,caption,shade) in enumerate([('front','4×4  /  STATION WAGON','#b4c79c'),('lift-front','4×4  /  HIGH TRAIL','#e9be7a'),('tracks-front','TRACKS  /  SNOWCAT','#85c8e8'),('six-front','6×6  /  EXPEDITION','#fb8c66')]):
        x=(i%2)*482;y=138+(i//2)*377
        view=ImageOps.fit(picture(src),(478,324),method=Image.Resampling.LANCZOS,centering=(.44,.5))
        poster.paste(view,(x,y));d.rectangle((x,y+324,x+477,y+373),fill='#203237')
        text(x+20,y+348,caption,24,shade)
    text(32,926,'HQ HITCH',29,GOLD)
    text(480,926,'FOUR VEHICLES',28,PAPER,'consolab','mm')
    text(930,926,'30 m WINCH',29,GOLD,anchor='rm')
    poster.save(OUT/'preview.png',optimize=True)
    if (OUT/'preview.png').stat().st_size>=1000000:
        poster.quantize(colors=256).save(OUT/'preview.png',optimize=True)
    assert (OUT/'preview.png').stat().st_size<1000000
    poster.save(PREVIEW/'fleet.jpg',quality=94,subsampling=0,optimize=True)


def gallery():
    # Keep the original three Workshop slots and append views of the new vehicles.
    shots=[('1-front','front'),('2-rear','rear'),('3-grille','grille'),('4-lift','lift-front'),
           ('5-tracks','tracks-front'),('6-six','six-front'),('7-tandem','six-rear'),('8-optics','lamps')]
    for file,src in shots:
        image=GALLERY/(file+'.jpg');picture(src).save(image,quality=93,subsampling=0,optimize=True)
        assert image.stat().st_size<1000000


if __name__=='__main__':
    cover(); gallery()
