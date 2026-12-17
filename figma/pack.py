#!/usr/bin/env python3
"""Build a self-contained Figma payload from authored Rakurs SVG files."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import subprocess
import tempfile
import os
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
NUMBER = re.compile(r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?(?:px)?$")
TRANSFORM = re.compile(r"(translate|scale)\(\s*([-+.\deE]+)(?:[,\s]+([-+.\deE]+))?\s*\)")
def trans2(t):
    x,y,sx,sy=0,0,1,1
    pos=0
    for m in TRANSFORM.finditer(t):
        if t[pos:m.start()].strip(" ,"):return None
        name,a,b=m.groups()
        a=float(a)
        if name=="translate":
            x+=sx*a; y+=sy*float(b or 0)
        else:
            sx*=a; sy*=float(b or a)
        pos=m.end()
    if t[pos:].strip(" ,") or not (sx>0 and sy>0):return None
    return x,y,sx,sy
HEX = re.compile(r"^#[0-9a-f]{6}$", re.I)
BLACK = "#181818"
SCREEN_IDS = {
    "S01_Register":"Регистрация","S02_Home":"Проекты","S03_NewProject":"Новый проект",
    "S04_Editor":"Редактор","S05_Media":"Медиатека","S06_Captions":"Субтитры",
    "S07_Audio":"Звук","S08_Export":"Экспорт","S09_Settings":"Настройки",
}
NAV = list(SCREEN_IDS)[1:8]
PRIMARY = {
    "S01_Register":[("Создать аккаунт / открыть проекты","S02_Home",[884,623,380,48]),
                     ("Войти в демо","S02_Home",[884,698,380,38])],
    "S02_Home":[("Новый проект","S03_NewProject",[1212,104,180,46])],
    "S03_NewProject":[("Создать проект","S04_Editor",[1180,768,212,48])],
    "S04_Editor":[("Перейти к экспорту","S08_Export",[1212,104,180,46])],
    "S05_Media":[("Из медиатеки в монтаж","S04_Editor",[275,460,310,46])],
    "S06_Captions":[("Вернуться к монтажу","S04_Editor",[275,460,310,46])],
    "S07_Audio":[("Проверить уровни","S04_Editor",[1172,272,220,44])],
    "S08_Export":[("Готово / в редактор","S04_Editor",[1172,752,220,48])],
    "S09_Settings":[("Готово / на главный","S02_Home",[1172,752,220,48])],
}
FORBIDDEN = {"script","foreignObject","iframe","object","embed","style","a"}
LABEL_STYLES = {"font-size","font-weight","fill","fill-opacity","opacity","text-anchor","dominant-baseline","font-style","letter-spacing","font-family"}

def tag(e):
    return str(e.tag).rsplit("}",1)[-1]

def num(v, default=None):
    if v is None:
        return default
    if not NUMBER.fullmatch(str(v).strip()):
        return None
    return float(str(v).strip().removesuffix("px"))

def as_color(value):
    v=str(value).strip().lower()
    if HEX.fullmatch(v):
        return v
    if re.fullmatch(r"#[\da-f]{3}",v):
        return "#"+"".join(a*2 for a in v[1:])
    if v in ("white","black"):
        return "#ffffff" if v=="white" else "#000000"
    return None

def style(e, p):
    s=dict(p)
    local={k:e.get(k) for k in LABEL_STYLES if e.get(k) is not None}
    for declaration in e.get("style","").split(";"):
        a,sep,b=declaration.partition(":")
        if sep and a.strip() in LABEL_STYLES:
            local[a.strip()]=b.strip()
    s.update(local)
    parent_opacity=num(p.get("_effective"),1) or 0
    local_opacity=num(local.get("opacity"),1)
    s["_effective"]=max(0,min(1,parent_opacity*(1 if local_opacity is None else local_opacity)))
    return s

def font_weight(s):
    v=str(s).lower()
    if v in ("bold","bolder"): return "Bold"
    n=num(v,400) or 400
    if n>=675:return "Bold"
    if n>=575:return "SemiBold"
    if n>=475:return "Medium"
    return "Regular"

def allowed_tree(r):
    for e in r.iter():
        if tag(e) in FORBIDDEN:
            raise ValueError(f"Недопустимый элемент {tag(e)}")
        for key,value in e.attrib.items():
            n=str(key).rsplit("}",1)[-1].lower()
            if n.startswith("on") or n=="src" or n=="href" and not re.fullmatch(r"#[\w.-]+",value):
                raise ValueError(f"Внешняя или активная ссылка: {n}")
            for ref in re.findall(r"url\(\s*['\"]?([^)'\"]+)",value,flags=re.I):
                if not re.fullmatch(r"#[\w.-]+",ref.strip()):
                    raise ValueError("Внешняя URL-ссылка")

def parse_svg(path, *, title, art_id, category=None, outline=False):
    data=path.read_bytes()
    if len(data)>2500000 or re.search(br"<!DOCTYPE|<!ENTITY",data,re.I):
        raise ValueError(f"{path.name}: недопустимый размер или декларация")
    r=ET.fromstring(data)
    if tag(r)!="svg": raise ValueError(f"{path.name}: ожидался svg")
    allowed_tree(r)
    view = r.get("viewBox","").replace(","," ").split()
    if len(view)==4:
        ox,oy,sw,sh=map(float,view)
    else:
        ox,oy,sw,sh=0,0,num(r.get("width"),1440),num(r.get("height"),900)
    if not (sw and sh and 0<sw<33000 and 0<sh<33000): raise ValueError(f"{path.name}: неверный размер SVG")
    exact_w=num(r.get("width"),sw)
    exact_h=num(r.get("height"),sh)
    width,height=(exact_w,exact_h) if exact_w and exact_h else (sw,sh)
    scale=width/sw
    text_compatible=abs(scale-height/sh)<0.0001
    labels=[]; unconverted=[]
    def visit(e, parent_style, oxs, oys, sxp, syp, transform_ok, in_defs=False):
        for child in list(e):
            name=tag(child)
            st=style(child,parent_style)
            t=child.get("transform","").strip()
            trans=trans2(t)
            dx,dy,scx,scy=trans or (0,0,1,1)
            ok=transform_ok and trans is not None and not any(child.get(a) for a in ("clip-path","mask","filter"))
            x0,y0=oxs+dx*sxp,oys+dy*syp
            mgx,mgy=sxp*scx,syp*scy
            defs=in_defs or name in {"defs","mask","clipPath","marker","symbol","pattern"}
            if name!="text":
                visit(child,st,x0,y0,mgx,mgy,ok,defs)
                continue
            if defs:continue
            val=(child.text or "").strip()
            if not val and len(child)==0:
                e.remove(child);continue
            x,y=num(child.get("x"),0),num(child.get("y"),0)
            sx,sy=num(child.get("dx"),0),num(child.get("dy"),0)
            size=num(st.get("font-size"),16)
            fill=as_color(st.get("fill",BLACK))
            base=st.get("dominant-baseline","alphabetic")
            anchor=st.get("text-anchor","start")
            fo=num(st.get("fill-opacity"),1)
            if (not ok or not text_compatible or any(q is None for q in (x,y,sx,sy,size,fo)) or
                not val or len(val)>500 or len(child)>0 or not fill or size*scale*mgy<5 or size*scale*mgy>350 or
                anchor not in ("start","middle","end") or base not in ("auto","alphabetic","middle","central","hanging") or
                st.get("font-style","normal")!="normal" or child.get("textLength") or child.get("rotate")):
                unconverted.append((val or "".join(child.itertext()))[:60]);continue
            letter = num(st.get("letter-spacing"),0) or 0
            family = st.get("font-family","Inter").split(",")[0].strip(" '\"")
            if family not in ("DejaVu Sans","DejaVu Sans Mono","Inter"):family="Inter"
            labels.append(dict(text=val,x=round(((x+sx)*mgx+x0-ox)*scale,3),y=round(((y+sy)*mgy+y0-oy)*scale,3),
                         size=round(size*scale*mgy,3),anchor=anchor,base="alpha" if base in ("auto","alphabetic") else base,
                         weight=font_weight(st.get("font-weight","400")),fill=fill,family=family,
                         letterSpacing=round(letter*scale*mgx,3),
                         opacity=max(0,min(1,st["_effective"]*fo))))
            e.remove(child)
    visit(r,style(r,{}),0,0,1,1,True)
    outlines=0
    if unconverted and outline:
        with tempfile.TemporaryDirectory(dir=BASE,prefix=".outline-") as name:
            folder=Path(name)
            folder.joinpath("input.svg").write_bytes(ET.tostring(r,encoding="utf-8"))
            env=dict(os.environ,XDG_CONFIG_HOME=name,XDG_CACHE_HOME=name)
            call=subprocess.run(["inkscape","input.svg","--batch-process",
                      "--actions=select-by-element:text;object-to-path;export-filename:output.svg;export-plain-svg;export-do"],
                      cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False,text=True,timeout=25)
            if call.returncode or not folder.joinpath("output.svg").exists():
                raise RuntimeError(f"{path.name}: не удалось перевести остаточные надписи в контуры: {call.stderr[-300:]}")
            r=ET.fromstring(folder.joinpath("output.svg").read_bytes());allowed_tree(r)
            count=sum(tag(e)=="text" for e in r.iter())
            if count:raise RuntimeError(f"{path.name}: {count} SVG text остались после outline.")
            outlines=len(unconverted)
            unconverted=[]
    rec={"id":art_id,"title":title,"svg":ET.tostring(r,encoding="unicode"),"labels":labels,
         "width":width,"height":height,"unconvertedText":len(unconverted),"outlinedText":outlines}
    if category:rec["category"]=category
    return rec

def model():
    out=[]
    for src in SCREEN_IDS:
        if src!="S01_Register":
            for i,to in enumerate(NAV):
                if src!=to:
                    out.append(dict(from_=src,to=to,kind="nav",label=SCREEN_IDS[to], box=[24,185+48*i,182,42]))
            if src!="S09_Settings":
                out.append(dict(from_=src,to="S09_Settings",kind="nav",label="Настройки",box=[24,824,182,44]))
        out.append(dict(from_=src,to=src,kind="theme",label="Переключить тему",box=[1308,16,40,38]))
        for label,to,box in PRIMARY[src]:
            out.append(dict(from_=src,to=to,kind="nav",label=label,box=box))
    for r in out:r["from"]=r.pop("from_")
    return out

def model_from_design(m):
    by_code={q["id"]:q["id"]+"_"+q["slug"] for q in m["screens"]}
    if set(by_code.values())!=set(SCREEN_IDS):raise ValueError("Набор идентификаторов screen-map не совпал.")
    routes=[]
    def add(src,to,kind,p,label=None):
        routes.append({"from":src,"to":to,"kind":kind,"label":label or p["name"],
                       "box":[p["x"],p["y"],p["w"],p["h"]]})
    for q in m["screens"]:
        key=by_code[q["id"]]
        if q["id"]!="S01":
            for j in m["commonNavigation"]:
                if by_code[j["target"]]!=key:add(key,by_code[j["target"]],"nav",j)
        add(key,key,"theme",m["themeSwitch"],"Переключить тему")
        for a in q["actions"]:
            overlay=q["id"]=="S08" and a["name"]=="Экспортировать"
            add(key,"ExportDone" if overlay else by_code[a["target"]],"overlay" if overlay else "nav",a)
    return routes

def build(project, routes_file=None, outline=False):
    design=project/"design"/"export"
    screens=[]
    for theme in ("Light","Dark"):
        for key, title in SCREEN_IDS.items():
            p=design/"screens"/f"{key}_{theme}.svg"
            q=parse_svg(p,title=title,art_id=key,outline=outline)
            if abs(q["width"]-1440)>0.01 or abs(q["height"]-900)>0.01:raise ValueError(f"{p.name}: размер должен быть 1440×900")
            q["theme"]=theme
            screens.append(q)
    if routes_file:
        supplied=json.loads(routes_file.read_text())
        routes=supplied.get("routes",[]) if isinstance(supplied,dict) else supplied
    elif (project/"design"/"screen-map.json").is_file():routes=model_from_design(json.loads((project/"design"/"screen-map.json").read_text()))
    else:routes=model()
    boards=[]; seen=set()
    for cat,d in [("diagrams",design/"diagrams"),("diagrams",project/"design"/"diagrams"),
                  ("diagrams",project/"docs"/"diagrams"),("proto",design/"prototypes"),
                  ("style",design/"ui-kits"),("style",design/"uikits"),("style",design/"style"),
                  ("style",design/"moodboard"),("style",design/"moodboards")]:
        for p in sorted(d.rglob("*.svg")) if d.is_dir() else []:
            if p.stem.lower() in seen:continue
            seen.add(p.stem.lower())
            boards.append(parse_svg(p,title=p.stem.replace("_"," "),art_id=p.stem,category="prototype" if cat=="proto" else cat,outline=outline))
    return dict(schema="rakurs.figma.v1",width=1440,height=900,screens=screens,routes=routes,boards=boards)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--project",type=Path,default=BASE.parent)
    ap.add_argument("--routes",type=Path)
    ap.add_argument("--out",type=Path,default=BASE/"Rakurs-Figma-Pack.json")
    ap.add_argument("--outline-residual",action="store_true",help="Use local Inkscape to outline labels that native import cannot preserve.")
    ns=ap.parse_args()
    p=build(ns.project,ns.routes,ns.outline_residual)
    out=json.dumps(p,ensure_ascii=False,separators=(",",":"))+"\n"
    if len(out.encode("utf-8"))>30000000:sys.exit("Набор превышает 30 МБ.")
    ns.out.write_text(out,encoding="utf-8")
    print(f"{len(p['screens'])} screens; {len(p['boards'])} boards; {len(p['routes'])} routes per theme")
    print(f"{sum(len(x['labels']) for x in p['screens']+p['boards'])} native labels; {sum(x['unconvertedText'] for x in p['screens']+p['boards'])} unsupported SVG text elements retained; {sum(x['outlinedText'] for x in p['screens']+p['boards'])} labels converted to vector outlines")
    print(Counter(x["category"] for x in p["boards"]))
