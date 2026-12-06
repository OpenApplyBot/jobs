"""Bounded, local social PNG generation (optional Pillow)."""
from io import BytesIO
import textwrap
from versioning import publish
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image=None
def card(out,title,subtitle,context=""):
    if Image is None:return None
    im=Image.new("RGB",(1200,630),"#000000")
    d=ImageDraw.Draw(im)
    def font(size,bold=False):
        try:return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",size)
        except OSError:return ImageFont.load_default(size=size)
    def lines(value,size,limit,width,y,color,bold=False):
        for s in textwrap.wrap(str(value),width=width)[:limit]:
            d.text((85,y),s,font=font(size,bold),fill=color);y+=size+12
        return y
    d.rounded_rectangle((60,55,1140,575),radius=28,outline="#333333",width=2)
    from pathlib import Path
    mark=Path(__file__).resolve().parent/"assets/brand/app-icon-violet.png"
    if mark.exists():
        logo=Image.open(mark).convert("RGBA");logo.thumbnail((66,66));im.paste(logo,(85,80),logo)
        d.text((170,92),"OpenApplyBot",font=font(42,True),fill="#A99BFF")
    else:d.text((85,92),"OpenApplyBot",font=font(42,True),fill="#A99BFF")
    y=lines(title,54,3,32,180,"#ffffff",True)
    y=lines(subtitle,27,2,62,min(y+16,437),"#c5c5c5")
    lines(context,22,1,78,526,"#A99BFF")
    buf=BytesIO();im.save(buf,format="PNG",optimize=True)
    return publish(out,"social","card.png",buf.getvalue())
