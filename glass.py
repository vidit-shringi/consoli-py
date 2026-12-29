"""Obsidian • two cached 1600x900 surfaces. No idle animation."""
import base64,io
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFilter

@lru_cache(2)
def scene(home):
    if home:
        data=base64.b64decode(Path(__file__).with_name('obsidian.b64').read_bytes())
        image=Image.open(io.BytesIO(data)).convert('RGB').resize((1600,900))
    else:
        image=Image.new('RGB',(1600,900),'#101011')
    d=ImageDraw.Draw(image,'RGBA')
    d.line((44,82,1556,82),(255,242,216,78))
    if not home:return image
    box=(45,651,1555,784)
    fog=image.crop(box).filter(ImageFilter.GaussianBlur(20))
    mask=Image.new('L',fog.size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,1509,132),28,255)
    image.paste(fog,box,mask)
    d.rounded_rectangle(box,28,(81,79,77,85),(223,211,194,135),2)
    for x in (550,1050):d.line((x,680,x,755),(228,213,191,130),2)
    gold='#efd9b7'
    d.line([(118,738),(125,710),(132,700),(169,700),(177,710),(184,738),(178,742),(165,730),(137,730),(125,742),(118,738)],gold,3)
    d.line((133,714,147,714),gold,3);d.line((140,707,140,721),gold,3)
    for x,y in [(164,711),(170,718)]:d.ellipse((x,y,x+4,y+4),gold)
    d.arc((646,702,739,815),185,257,gold,4)
    for x,y in [(616,701),(619,723),(633,689),(670,701),(676,723)]:
        d.line([(659,705),((659+x)//2,min(705,y)-10),(x,y)],gold,3)
    d.rounded_rectangle((1128,696,1188,735),5,outline=gold,width=3)
    d.line((1158,736,1158,744),gold,3);d.line((1142,744,1174,744),gold,3)
    return image
