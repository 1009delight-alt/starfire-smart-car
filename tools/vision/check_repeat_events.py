from pathlib import Path
import runpy
s=runpy.run_path("openmv4h7plus/test/test_scene45.py")
m=s["m"]
for path in sorted(Path(s["SCENE"]).glob("四色/*.gif")):
    if int(path.name.split("_")[0])<65: continue
    count=m.Counter()
    hits=[]
    for frame,rgb in enumerate(s["load_frames"](path)):
        c,_=m.detect_color(s["Img"](rgb))
        for _ in range(s["COLOR_REPEAT"]):
            if count.update(c):hits.append((m.LABELS[c],frame))
    expected=path.stem.split("_")[1]
    assert "".join(c for c,f in hits)==expected,(expected,hits)
    assert all(abs(f-(.36+i*.72)/.05)<7.2 for i,(c,f) in enumerate(hits)),(expected,hits)
    print(expected,hits)
