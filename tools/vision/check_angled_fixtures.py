from pathlib import Path
from PIL import Image,ImageDraw
import runpy
r=Path("openmv4h7plus/test/右前45度场景")
s=runpy.run_path("openmv4h7plus/MAIN/main.py")
class Frame:
    def __init__(self,img):self.get_pixel=lambda x,y:img.getpixel((x,y))
ok=0
for p in sorted(r.glob("四色/*.gif")):
    with Image.open(p) as im:
        count=s["Counter"]()
        for i in range(im.n_frames):
            im.seek(i)
            count.update(s["vote_color"](Frame(im.convert("RGB"))))
        if count.seq().replace("-","")==p.stem.split("_")[1]:ok+=1
        else:print(p.name,count.seq())
print("vote matches",ok)
pick=[("01_*",8),("08_*",24),("25_*",0),("33_*",0),("37_*",0),("53_*",0)]
out=Image.new("RGB",(960,480))
for j,(pat,f) in enumerate(pick):
    with Image.open(next(r.glob("*/"+pat))) as im:
        im.seek(f);out.paste(im.convert("RGB"),(320*(j%3),240*(j//3)))
out.save(r/"预览.jpg",quality=88)
