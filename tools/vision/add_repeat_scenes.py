from pathlib import Path
import csv
source = Path("tools/vision/make_angled_fixtures.py").read_text(encoding="utf-8-sig")
exec(source.split("items=[]")[0])
orders = ["RRGB","YBBG","BGYY","RGRB","GYBG","BRYR","RRGG","BYBY","GYYG","RRRB","BYYY","GGRG","YBYY","RRRR","GGGG","BBBB","YYYY"]
index = root/"标签.csv"
page = root/"浏览.html"
htmltext = page.read_text(encoding="utf-8")
anchor = "<h2>四色</h2>"
assert anchor in htmltext
rows = list(csv.reader(index.open(encoding="utf-8-sig")))
assert len(rows)==65
cards=[]
for i,order in enumerate(orders,65):
    case=cases[(i-65)%len(cases)]
    frames=[scene("四色",order,p,case,i).quantize(colors=48,dither=Image.Dither.NONE) for p in np.arange(-.36,2.53,.05)]
    filename=f"四色/{i}_{order}_{case[0]}.gif"
    frames[0].save(root/filename,save_all=True,append_images=frames[1:],duration=120,loop=0,disposal=2)
    rows.append([filename,"四色",case[0],order])
    cards.append(f'<figure><a href="{filename}"><img loading="lazy" src="{filename}"></a><figcaption>{order} · {case[0]}</figcaption></figure>')
with index.open("w",encoding="utf-8-sig",newline="") as f:
    csv.writer(f).writerows(rows)
page.write_text(htmltext.replace(anchor,'<h2 id="repeats">同色重复</h2><section>'+''.join(cards)+'</section>'+anchor),encoding="utf-8")
