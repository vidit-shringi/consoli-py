"""Static glass compositor and extruded ASCII monogram. No continuous rendering loop."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import math,random
from functools import lru_cache
@lru_cache(2)
def scene(home):
    layer=Image.new('RGB',(320,180),'#060c18')
    d=ImageDraw.Draw(layer)
    for x,y,r,c in [(266,48,71,'#41238c'),(142,149,41,'#053d50'),(19,9,32,'#063347'),(270,86,33,'#008b93'),(225,32,27,'#5e63cd')]:
        d.ellipse((x-r,y-r,x+r,y+r),c)
    image=layer.filter(ImageFilter.GaussianBlur(29)).resize((1600,900))
    d=ImageDraw.Draw(image,'RGBA')
    for x in range(0,1600,32):
        for y in range(0,900,32):d.point((x,y),(177,228,255,80))
    def panel(box,r=28):
        d.rounded_rectangle(box,r,(7,13,29,121),(193,233,251,70),2)
        x,y,w,h=box;d.line((x+r,y,w-r,y),(215,248,255,98),1)
    panel((25,12,1575,92))
    if not home:return image
    panel((44,127,1556,582),44)
    for i in range(3):
        x=45+i*510;panel((x,611,x+490,736))
    # Orthographic projection of an extruded V, shaded using ASCII density.
    pen=Image.new('RGBA',image.size)
    draw=ImageDraw.Draw(pen)
    pts=[(-228,-146),(-105,-146),(0,63),(105,-146),(228,-146),(58,172),(-58,172)]
    def project(pt,z):
        x,y=pt
        return (1186+x*.94+z*.59,350+y*.89-x*.15+z*.46)
    for i in range(3):
        draw.ellipse((878+i*30,213+i*9,1486-i*30,505-i*9),outline=(116,255,223,62),width=1)
    for z in range(60,0,-3):
        draw.polygon([project(p,z) for p in pts],fill='#152546',outline='#8675ec' if z%12 else '#b4a9ff')
    front=[project(p,0) for p in pts]
    draw.polygon(front,fill='#071d33',outline='#94ffdc',width=3)
    mask=Image.new('1',image.size)
    ImageDraw.Draw(mask).polygon(front,1)
    rng=random.Random(512)
    font=ImageFont.truetype('DejaVuSansMono-Bold.ttf',13)
    for y in range(175,520,13):
        for x in range(960,1410,9):
            if mask.getpixel((x,y)):
                draw.text((x-4,y-9),rng.choice('01/+:>VX#'),font=font,fill=rng.choice(['#69ffd5','#bcfff3','#09bfae','#71e6ff']))
    image.paste(pen,(0,0),pen)
    return image
