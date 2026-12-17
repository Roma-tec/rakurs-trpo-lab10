"use strict";
const W = 1440, H = 900, THEMES = ["Light", "Dark"];
const IDS = [
  "S01_Register", "S02_Home", "S03_NewProject", "S04_Editor", "S05_Media",
  "S06_Captions", "S07_Audio", "S08_Export", "S09_Settings"
];
const FONT = { Regular: {family:"Inter",style:"Regular"}, Medium:{family:"Inter",style:"Medium"},
  SemiBold:{family:"Inter",style:"Semi Bold"}, Bold:{family:"Inter",style:"Bold"} };
const FONT_BY_FAMILY = new Map();
const FAMILY_NAMES=["Inter","DejaVu Sans","DejaVu Sans Mono"];
const THEMECOLOR = {
  Light:{panel:"#F7FAF6",fg:"#163333",muted:"#456461",line:"#BFD1C9",accent:"#086A62",action:"#FFFFFF",error:"#A42528",off:"#DDE9E3"},
  Dark:{panel:"#122524",fg:"#EFF9EC",muted:"#A6C3B9",line:"#32504C",accent:"#9CE4BA",action:"#102822",error:"#FFA3A4",off:"#243D38"}
};
const START = IDS[0];
function invariant(ok, message) { if (!ok) throw new Error(message); }
function str(v, max) { return typeof v === "string" && v.length <= max; }
function hex(v) { return typeof v === "string" && /^#[a-f0-9]{6}$/i.test(v); }
function point(x, lim) { return Number.isFinite(x) && Math.abs(x) <= lim; }
function color(s) {return {r:parseInt(s.slice(1,3),16)/255,g:parseInt(s.slice(3,5),16)/255,b:parseInt(s.slice(5,7),16)/255};}
function solid(s, opacity) { const p={type:"SOLID",color:color(s)}; if(opacity!==undefined)p.opacity=opacity; return p;}
function safeSvg(svg) {
  invariant(str(svg, 2500000) && /^<svg(?:\s|>)/.test(svg.trim()), "В наборе должен быть SVG.");
  invariant(!/<\/?(?:[\w.-]+:)?(?:script|foreignObject|iframe|object|embed|style|a)\b|\s(?:on[a-z]+|src)\s*=|<!DOCTYPE|<!ENTITY|<!--|<\?/i.test(svg),
    "Набор содержит неподдерживаемые активные элементы SVG.");
  for (const m of svg.matchAll(/\b(?:xlink:)?href\s*=\s*(["'])(.*?)\1/gi)) invariant(/^#[\w.-]+$/.test(m[2]), "Внешние ссылки в SVG запрещены.");
  for (const m of svg.matchAll(/url\(\s*(["']?)([^)"']+)\1\s*\)/gi)) invariant(/^#[\w.-]+$/.test(m[2].trim()),"Внешние URL в SVG запрещены.");
}
function validate(p) {
  invariant(p && p.schema === "rakurs.figma.v1" && p.width===W && p.height===H,"Откройте Rakurs-Figma-Pack.json из поставки.");
  invariant(Array.isArray(p.screens) && p.screens.length===18 && Array.isArray(p.routes) && p.routes.length<=180 && Array.isArray(p.boards) && p.boards.length<=75,"Некорректный состав набора.");
  const found = new Set();
  for (const s of p.screens) {
    invariant(s && IDS.includes(s.id) && THEMES.includes(s.theme) && str(s.title,140) && !found.has(s.theme+":"+s.id),"Повтор или неизвестный экран.");
    found.add(s.theme+":"+s.id);
    validateArt(s);
  }
  for(const a of p.boards) {
    invariant(a && str(a.id,140)&&str(a.title,140)&&["diagrams","prototype","style"].includes(a.category),"Неизвестный материал.");
    validateArt(a);
  }
  const routeKeys=new Set();
  for (const r of p.routes) {
    invariant(r && IDS.includes(r.from) && (IDS.includes(r.to) || r.to==="ExportDone") && str(r.label,140) &&
      Array.isArray(r.box) && r.box.length===4 && r.box.every(Number.isFinite) &&
      r.box[0]>=0 && r.box[1]>=0 && r.box[2]>=17 && r.box[3]>=17 && r.box[0]+r.box[2]<=W && r.box[1]+r.box[3]<=H,
      "Ошибка координат или назначения клика.");
    invariant(r.kind==="nav" || r.kind==="theme" || r.kind==="overlay","Неизвестный тип перехода.");
    invariant(r.kind==="overlay" ? r.from==="S08_Export"&&r.to==="ExportDone" : IDS.includes(r.to), "Некорректная цель перехода.");
    invariant(r.kind!=="theme" || r.from===r.to, "Переключение темы должно оставить экран.");
    if(r.kind==="nav") invariant(r.from!==r.to, "Цикл перехода на тот же экран.");
    const k=r.from+":"+r.box.join(","); invariant(!routeKeys.has(k),"Две цели одной кнопки.");routeKeys.add(k);
  }
  for (const id of IDS) {
    const reached = new Set([START]);
    for(let i=0;i<IDS.length;i++)for(const r of p.routes)if(r.kind==="nav"&&reached.has(r.from))reached.add(r.to);
    invariant(reached.has(id), "Нет маршрута от регистрации: "+id);
  }
}
function validateArt(s) {
  safeSvg(s.svg);
  invariant(Array.isArray(s.labels)&&s.labels.length<=1000, "Некорректные подписи SVG.");
  for(const t of s.labels) invariant(t && str(t.text,500) && point(t.x,30000)&&point(t.y,30000)&& t.size>=5&&t.size<=350&&
    ["start","middle","end"].includes(t.anchor) && ["alpha","middle","central","hanging"].includes(t.base) &&
    ["Regular","Medium","SemiBold","Bold"].includes(t.weight) && hex(t.fill) && (t.family===undefined||FAMILY_NAMES.includes(t.family)) &&
    (t.letterSpacing===undefined||point(t.letterSpacing,100)) && Number.isFinite(t.opacity) && t.opacity>=0 && t.opacity<=1,
    "Некорректная нативная подпись.");
}
function txt(parent, value, x, y, size, weight, fill, family, letterSpacing) {
  const n=figma.createText(); parent.appendChild(n); n.name="Text / "+value.slice(0,55);
  n.fontName=FONT_BY_FAMILY.get(family+":"+weight)||FONT[weight]; n.fontSize=size;
  if(Number.isFinite(letterSpacing))n.letterSpacing={unit:"PIXELS",value:letterSpacing};
  n.lineHeight={unit:"PIXELS",value:size};
  n.characters=value; n.fills=[solid(fill)];n.x=x;n.y=y;return n;
}
function frame(parent, name, x, y, w, h, fill) {
  const n=figma.createFrame(); parent.appendChild(n);n.name=name;n.resize(w,h);n.x=x;n.y=y;
  n.fills=fill?[solid(fill)]:[];n.clipsContent=!!fill;return n;
}
function rect(parent,name,x,y,w,h,fill,alpha) {
  const n=figma.createRectangle();parent.appendChild(n);n.name=name;n.resize(w,h);n.x=x;n.y=y;n.fills=[solid(fill,alpha)];return n;
}
function importArt(parent, art, labelScale) {
  const source=figma.createNodeFromSvg(art.svg); parent.appendChild(source);
  source.name="Векторный SVG / " + art.title;source.x=0;source.y=0;
  let imported=0;
  for(const t of art.labels) {
    const yoff=t.base==="hanging"?0.20:t.base==="middle"||t.base==="central"?0.5:0.80;
    const label=txt(parent,t.text,t.x*labelScale,(t.y-t.size*yoff)*labelScale,t.size*labelScale,t.weight,t.fill,t.family,t.letterSpacing);
    label.opacity=t.opacity;
    if(t.anchor==="end")label.x-=label.width;
    if(t.anchor==="middle")label.x-=label.width/2;
    imported++;
  }
  return imported;
}
function makeKit(parent,theme,x,y) {
  const c=THEMECOLOR[theme]; const kit=frame(parent,"Native UI Kit / "+theme,x,y,1060,380,c.panel);
  txt(kit,"UI Kit · "+theme,28,18,28,"Bold",c.fg);
  txt(kit,"Редактируемые компоненты · State",28,59,15,"Medium",c.muted);
  for (const [family,startX] of [["Button",25],["Input",540]]) {
    const variants=[];
    for(const [i,state] of ["Default","Focus","Disabled","Error"].entries()) {
      const o=figma.createComponent(); kit.appendChild(o);o.name="State="+state;o.resize(220,51);
      o.x=startX+(i%2)*236;o.y=111+Math.floor(i/2)*83;o.cornerRadius=9;
      const isAction=family==="Button" && state==="Default";
      o.fills=[solid(state==="Disabled"?c.off:isAction?c.accent:c.panel)];
      o.strokes=[solid(state==="Error"?c.error:state==="Focus"?c.accent:c.line)];o.strokeWeight=state==="Focus"?2:1;
      txt(o,family==="Button"?"Продолжить":"Название проекта",14,9,16,"SemiBold",isAction?c.action:state==="Error"?c.error:c.fg);
      txt(o,state,14,30,11,"Regular",isAction?c.action:c.muted);
      variants.push(o);
    }
    const group=figma.combineAsVariants(variants,kit);group.name=family+" / "+theme;
  }
}
function createOverlay(page,theme,x,y) {
  const c=THEMECOLOR[theme]; const o=frame(page, "Подтверждение экспорта · "+theme, x,y,440,230,c.panel);
  o.cornerRadius=18;
  txt(o,"Макет готов к экспорту",32,30,26,"Bold",c.fg);
  txt(o,"Это прототип: файл не скачивается.",32,78,16,"Regular",c.muted);
  txt(o,"Сверьте формат в окне экспорта.",32,104,16,"Regular",c.muted);
  const close=rect(o,"Закрыть",32,156,376,45,c.accent);close.cornerRadius=8;
  const t=txt(o,"Вернуться к настройкам",58,167,16,"SemiBold",c.action);
  const hit=rect(o,"Hotspot / Закрыть",32,156,376,45,"#FFFFFF",0.005);
  return {o,hit};
}
async function runImport(p) {
  validate(p);
  invariant(figma.editorType==="figma","Откройте пустой файл Figma Design, не FigJam.");
  invariant(figma.root.children.length===1 && figma.currentPage.children.length===0 &&
    !figma.currentPage.getPluginData("rakurs"), "Импорт возможен только в новый файл с одной пустой страницей. Существующий файл не изменён.");
  FONT_BY_FAMILY.clear();
  if(typeof figma.listAvailableFontsAsync==="function") {
    const all=(await figma.listAvailableFontsAsync()).map(x=>x.fontName);
    const normalize=s=>s.toLowerCase().replace(/[^a-z0-9]/g,"");
    const regular=all.find(f=>normalize(f.family)==="inter" && normalize(f.style)==="regular");
    invariant(regular,"Figma не нашла Inter Regular. Установите доступный шрифт Inter и повторите.");
    for(const key of Object.keys(FONT)) {
      const match=all.find(o=>normalize(o.family)==="inter" && normalize(o.style)===normalize(key));
      FONT[key]=match||regular;
      for(const fam of FAMILY_NAMES) {
        const byFamily=all.filter(o=>normalize(o.family)===normalize(fam));
        const other=byFamily.find(o=>normalize(o.style)===normalize(key))
          || (key==="Regular" && byFamily.find(o=>normalize(o.style)==="book"))
          || (["Medium","SemiBold"].includes(key)&&byFamily.find(o=>normalize(o.style)==="bold"));
        if(other)FONT_BY_FAMILY.set(fam+":"+key,other);
      }
    }
  }
  const uniqueFonts=new Map([...Object.values(FONT),...FONT_BY_FAMILY.values()].map(f=>[f.family+":"+f.style,f]));
  for(const f of uniqueFonts.values()) await figma.loadFontAsync(f);
  const page=figma.currentPage;
  const originalName=page.name, oldStarts=page.flowStartingPoints;
  const nodes=[],pages=[];
  let labels=0; const frames=new Map(), overlays=new Map();let startPointsOK=false;
  try {
    page.name="01 · Дизайн и интерактивный прототип";
    for(const [ti,theme] of THEMES.entries()) {
      for(const [i,id] of IDS.entries()) {
        const s=p.screens.find(x=>x.id===id&&x.theme===theme);
        const x=(i%3)*1515, y=ti*3090+Math.floor(i/3)*985;
        const f=frame(page,id+" · "+theme+" · "+s.title,x,y,W,H,THEMECOLOR[theme].panel);nodes.push(f);
        labels+=importArt(f,s,1);frames.set(theme+":"+id,f);
      }
    }
    if(p.routes.some(r=>r.kind==="overlay")) {
      for(const [i,t] of THEMES.entries()){
        const a=createOverlay(page,t,4660,i*3090);overlays.set(t,a.o);nodes.push(a.o);
        await a.hit.setReactionsAsync([{trigger:{type:"ON_CLICK"},actions:[{type:"CLOSE"}]}]);
      }
    }
    let reactions=0;
    for(const theme of THEMES)for(const r of p.routes) {
      const src=frames.get(theme+":"+r.from);
      const dst=r.kind==="overlay"?overlays.get(theme):frames.get((r.kind==="theme"?(theme==="Light"?"Dark":"Light"):theme)+":"+r.to);
      const h=rect(src,"Hotspot / "+r.label,...r.box,"#FFFFFF",0.005);
      await h.setReactionsAsync([{trigger:{type:"ON_CLICK"},actions:[{type:"NODE",destinationId:dst.id,
        navigation:r.kind==="overlay"?"OVERLAY":"NAVIGATE",transition:null,preserveScrollPosition:false}]}]);
      reactions++;
    }
    try {
      page.flowStartingPoints = THEMES.map(theme=>({nodeId:frames.get(theme+":"+START).id,name:"Ракурс · "+theme}));
      startPointsOK=page.flowStartingPoints.length===2;
    } catch (e) { startPointsOK=false; }
    const d=figma.createPage();pages.push(d);d.name="02 · Диаграммы";
    const k=figma.createPage();pages.push(k);k.name="03 · Вайрфреймы и UI-киты";
    await figma.setCurrentPageAsync(d);
    let counters={diagrams:0,proto:0};
    for(const a of p.boards.filter(a=>a.category==="diagrams")) {
      const i=counters.diagrams++;
      const f=frame(d,a.title,(i%3)*1750,Math.floor(i/3)*1300,Math.min(a.width||1440,1700),Math.min(a.height||900,1250),null);
      labels+=importArt(f,a,1);
    }
    await figma.setCurrentPageAsync(k);
    makeKit(k,"Light",0,0);makeKit(k,"Dark",1140,0);
    for(const a of p.boards.filter(a=>a.category!=="diagrams")) {
      const i=counters.proto++;
      const f=frame(k,a.title,(i%3)*1750,480+Math.floor(i/3)*1300,Math.min(a.width||1440,1700),Math.min(a.height||900,1250),null);
      labels+=importArt(f,a,1);
    }
    await figma.setCurrentPageAsync(page);
    page.selection=[frames.get("Light:"+START)];
    figma.viewport.scrollAndZoomIntoView(page.selection);
    page.setPluginData("rakurs","v1");
    return {screens:frames.size, boards:p.boards.length, labels, reactions,startPointsOK,overlays:overlays.size,nativeSets:4};
  } catch(e) {
    // Roll back only nodes/pages produced by this attempt, never pre-existing content.
    await figma.setCurrentPageAsync(page);
    for (const n of nodes.reverse()) if(!n.removed)n.remove();
    for (const pg of pages.reverse())if(!pg.removed)pg.remove();
    page.name=originalName;
    try{page.flowStartingPoints=oldStarts;}catch(_){}
    throw e;
  }
}
let busy=false;
if(typeof figma!=="undefined"&&typeof __html__!=="undefined") {
  figma.showUI(__html__,{width:440,height:370,themeColors:true});
  figma.ui.onmessage=async(m)=>{
    if(!m||m.type!=="import"||busy)return;
    busy=true;
    try{const counts=await runImport(m.pack);figma.ui.postMessage({type:"success",counts});}
    catch(e){figma.ui.postMessage({type:"error",message:String(e.message||e)});}
    finally{busy=false;}
  };
}
if(typeof module!=="undefined") module.exports={runImport,validate,safeSvg,IDS,THEMES};
