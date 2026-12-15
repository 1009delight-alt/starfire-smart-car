from pathlib import Path
from itertools import permutations
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import csv, html, zipfile
root=Path("openmv4h7plus/test/右前45度场景")
root.mkdir(exist_ok=True,parents=True)
W,H=320,240
v,u=np.mgrid[:H,:W]
palette=dict(R=(193,48,41),G=(39,153,69),B=(32,78,172),Y=(232,191,37))
cases=[("基准",45,1,1),("较远",45,1.48,1),("近距离",45,.78,1),("偏正面",37,1,1),("更斜",53,1,1),("暖光",45,1,1),("弱光",45,1,.61),("侧影",45,1,1),("运动模糊",45,1,1),("局部遮挡",45,1,1),("车身倾斜",45,1,1),("强反光",45,1,1)]
def scene(kind,order,travel,case,seed):
    name,deg,dist,gain=case
    a=np.radians(deg)
    U=(u-159.5)/285
    V=(119.5-v)/285
    if name=="车身倾斜":
        U,V=.997*U-.075*V,.075*U+.997*V
    x=np.sin(a)+np.cos(a)*U
    z=np.cos(a)-np.sin(a)*U
    y=V-.09
    t=dist/x
    wx=t*z+travel
    wy=.44+t*y
    floor=wy<0
    gf=.44/np.maximum(-y,.001)
    fx=x*gf
    fz=z*gf+travel
    rng=np.random.default_rng(seed)
    texture=rng.normal(0,1.6,(H,W))+2*np.sin(wx*67)+2*np.sin(wy*52)
    im=np.empty((H,W,3))
    im[:]=[191,187,177]
    im[floor]=[223,222,213]
    im[floor & (abs(fx-.53)<.025)]=[45,47,44]
    im[(~floor)&(wy<.035)]=[122,119,109]
    center=dist/np.tan(a)
    def coords(pos,size):
        return (pos-wx)/size,(wy-(.44-.09*dist/np.sin(a)))/size
    if kind=="四色":
        for i,c in enumerate(order):
            X,Y=coords(center+i*.72,.42)
            im[(abs(X)<.5)&(abs(Y)<.5)]=palette[c]
    else:
        X,Y=coords(center,.51)
        square=(abs(X)<.5)&(abs(Y)<.5)
        circ=X*X+Y*Y<.25
        blue=(26,68,141)
        if kind in ("P牌","纯蓝方牌","白条蓝牌"):
            im[square]=blue
            if kind=="P牌":
                stem=(X>-.19)&(X<-.094)&(abs(Y)<.34)
                outer=((X+.018)/.219)**2+((Y-.14)/.20)**2<1
                inner=((X+.018)/.115)**2+((Y-.14)/.097)**2<1
                im[stem|(outer & ~inner)]=[244,243,235]
            elif kind=="白条蓝牌": im[(abs(Y)<.08)&(abs(X)<.32)]=243
        elif kind in ("左转","右转","无箭头圆牌"):
            im[circ]=blue
            if kind!="无箭头圆牌":
                xx=X if kind=="右转" else -X
                s=(xx+Y)/1.414
                b=(Y-xx)/1.414
                im[((s>-.34)&(s<.075)&(abs(b)<.068))|((s>=.06)&(s<.37)&(abs(b)<(.37-s)*.72))]=245
        if name=="局部遮挡":
            im[(X>.29)&(X<.42)&(Y<.12)]=[110,105,94]
    if name=="局部遮挡" and kind=="四色":
        im[(np.mod(wx-center+.36,.72)>.49)&(np.mod(wx-center+.36,.72)<.53)&(wy<.34)&(~floor)]=113
    lum=(.91+.08*u/W+.04*v/H)*gain
    if name=="侧影": lum*=np.clip(.61+3*(wx-.17*wy)%3, .61,1) if False else np.where(np.sin(wx*4+wy*3)>.2,.64,1)
    if name=="暖光": im*=np.array([1.10,.96,.76])
    im=im*lum[:,:,None]+texture[:,:,None]
    if name=="强反光":
        fog=.66*np.exp(-((u-175)/55)**2-((v-107)/43)**2)
        im=im*(1-fog[:,:,None])+249*fog[:,:,None]
    if name=="运动模糊":
        im=np.mean([np.pad(im,((0,0),(4,4),(0,0)),mode="edge")[:,j:j+W] for j in range(0,9,2)],axis=0)
    return Image.fromarray(np.clip(im,0,255).astype("uint8"))
items=[]
def save(kind,order,idx,frames,label):
    folder=root/("四色" if kind=="四色" else "标牌")
    folder.mkdir(exist_ok=True)
    path=folder/f"{len(items)+1:02}_{order or kind}_{cases[idx][0]}.{'gif' if len(frames)>1 else 'png'}"
    if len(frames)>1: frames[0].save(path,save_all=True,append_images=frames[1:],duration=120,loop=0,disposal=2)
    else: frames[0].save(path)
    items.append((str(path.relative_to(root)).replace(chr(92),"/"),kind,cases[idx][0],label))
for n,seq in enumerate(permutations("RGBY")):
    order="".join(seq)
    idx=n%len(cases)
    frames=[scene("四色",order,p,cases[idx],n) for p in np.arange(-.36,2.53,.05)]
    save("四色",order,idx,frames,order)
for kind in ("P牌","左转","右转"):
    for i in range(len(cases)):
        save(kind,"",i,[scene(kind,"",0,cases[i],i)],kind)
for i,kind in enumerate(("空场","纯蓝方牌","无箭头圆牌","白条蓝牌")):
    save(kind,"",0,[scene(kind,"",0,cases[0],i)],"无有效标志")
with (root/"标签.csv").open("w",encoding="utf-8-sig",newline="") as f:
    writer=csv.writer(f);writer.writerow(("文件","对象","条件","真值"));writer.writerows(items)
page="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>右前 45° 视觉测试</title><style>body{font:16px system-ui;margin:2rem;background:#f4f4ef;color:#202422}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1rem}figure{margin:0;background:white;padding:.7rem}img{width:100%;display:block}figcaption{padding:.5rem 0}</style><h1>右前 45° 视觉测试</h1><p>按竖直牌面平行于行车方向、相机略微俯视合成。320 × 240。点击图片可单独打开。用车上相机拍屏时，让光轴正对屏幕，避免重复叠加侧视角。</p><p>四色动图按行车顺序读取，R 红、G 绿、B 蓝、Y 黄。每轮开始前重置颜色计数。标牌静止显示时可连续采帧。标签给出场景真值，遮挡、反光、斜视及白条蓝牌可用于检查漏检和误报。</p>"""
for group in ("四色","P牌","左转","右转","反例"):
    page+=f"<h2>{group}</h2><section>"
    for path,k,c,l in items:
        if (group==k or (group=="反例" and l=="无有效标志")):
            page+=f'<figure><a href="{path}"><img loading="lazy" src="{path}"></a><figcaption>{k} · {c} · {l}</figcaption></figure>'
    page+="</section>"
(root/"浏览.html").write_text(page,encoding="utf-8")
for path,*_ in items:
    with Image.open(root/path) as img:
        assert img.size==(320,240)
        for n in range(img.n_frames):img.seek(n);img.load()
assert len(items)==64
print(root.resolve(),len(items))
