"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const cp=require("node:child_process");
const {validate,runImport,safeSvg,IDS,THEMES}=require("./main.js");
const svg='<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="900" viewBox="0 0 1440 900"><rect width="1440" height="900" fill="#ffffff"/></svg>';
const SAMPLE_LABEL={text:"НАБЕРЕЖНАЯ",x:120,y:99,size:28,anchor:"start",base:"alpha",weight:"Bold",fill:"#333333",opacity:1};
const routes=JSON.parse(cp.execFileSync("python",["-B","-c","import json;import pack;print(json.dumps(pack.model()))"],{cwd:__dirname,encoding:"utf8"}));
let passed=0;
function check(name,fn){return Promise.resolve().then(fn).then(()=>{passed++;console.log("PASS",name);});}
function mock(opts={}) {
 let serial=0, reactCount=0; const byId=new Map(), fonts=[];
 let figma;
 function n(type,parent) {
  const z={id:String(++serial),type,parent:null,children:[],removed:false,p:null,_reactions:[],_starts:[],
    name:type,x:0,y:0,width:100,height:100,selection:[],get reactions(){return this._reactions;},
    get flowStartingPoints(){return this._starts;},
    set flowStartingPoints(v){if(opts.noStarts)throw Error("Read-only page starts"); this._starts=v;},
    get characters(){return this._chars;},
    set characters(v){this._chars=v;this.width=(v.length||1)*(this.fontSize||16)*.49;},
    setPluginData(k,v){this.p=[k,v];},getPluginData(k){return this.p?.[0]===k?this.p[1]:"";},
    resize(w,h){assert(w>0&&h>0);this.width=w;this.height=h;},
    appendChild(o){if(o.parent)o.parent.children.splice(o.parent.children.indexOf(o),1);o.parent=this;this.children.push(o);},
    remove(){this.removed=true; if(this.parent)this.parent.children.splice(this.parent.children.indexOf(this),1); this.parent=null;},
    async setReactionsAsync(rs){
      assert(["RECTANGLE","FRAME","COMPONENT"].includes(this.type));
      reactCount++;
      if(reactCount===opts.failOnReaction)throw Error("injected reaction failure");
      for(const r of rs){assert.equal(r.trigger.type,"ON_CLICK");assert(r.actions.length>0);
        for(const a of r.actions){
          if(a.type==="CLOSE")continue;
          assert.equal(a.type,"NODE");assert(["NAVIGATE","OVERLAY"].includes(a.navigation));assert.equal(a.transition,null);
          const target=byId.get(a.destinationId);
          assert(target && target.type==="FRAME" && !target.removed);
          function pageOf(x){while(x.type!=="PAGE")x=x.parent;return x;}
          assert.equal(pageOf(target),pageOf(this));
        }
      }
      this._reactions=rs;
    }
  };
  if(parent)parent.appendChild(z);byId.set(z.id,z);return z;
 }
 const root=n("DOCUMENT");
 const page=n("PAGE",root);page.name="Page 1";
 figma={root,currentPage:page,editorType:"figma", byId,fonts,
   viewport:{scrollAndZoomIntoView(a){assert(a.length>0);}},
   async setCurrentPageAsync(p){assert.equal(p.type,"PAGE");assert(root.children.includes(p));figma.currentPage=p;},
   createText(){return n("TEXT",figma.currentPage);},createRectangle(){return n("RECTANGLE",figma.currentPage);},
   createFrame(){return n("FRAME",figma.currentPage);},createPage(){return n("PAGE",root);},createComponent(){return n("COMPONENT",figma.currentPage);},
   createNodeFromSvg(txt){safeSvg(txt);return n("SVG",figma.currentPage);},
   async listAvailableFontsAsync(){return ["Regular","Medium","Semi Bold","Bold"].map(style=>({fontName:{family:"Inter",style}}));},
   async loadFontAsync(f){assert(f.family&&f.style);fonts.push(f.style);},
   combineAsVariants(a,parent){const g=n("COMPONENT_SET",parent);assert.equal(a.length,4);for(const x of a){assert(x.name.startsWith("State="));g.appendChild(x);}return g;}
 };
 global.figma=figma;return figma;
}
const fixture={schema:"rakurs.figma.v1",width:1440,height:900,
  screens:THEMES.flatMap(theme=>IDS.map(id=>({svg,id,theme,title:id,labels:[SAMPLE_LABEL]}))),
  routes,boards:[{svg,id:"Test_Diagram",title:"Use Case",category:"diagrams",labels:[SAMPLE_LABEL],width:1440,height:900}]};
async function run(){
 await check("fixture structure",()=>validate(fixture));
 await check("SVG security: scripts, external resources and event attributes refused",()=>{
   for (const payload of ['<svg><script>alert(1)</script></svg>','<svg><path onload="a"/></svg>','<svg><image href="https://example.com/a.png"/></svg>','<svg><rect fill="url(https://example.com/a)"/></svg>'])
     assert.throws(()=>safeSvg(payload));
   safeSvg('<svg><rect fill="url(#x)"/><use href="#rect"/></svg>');
 });
 await check("missing title, stale routes, missing navigation rejected",()=>{
   const p=structuredClone(fixture);p.screens[0].title=3;assert.throws(()=>validate(p));
   const q=structuredClone(fixture);q.routes[0].box=[-1,0,20,20];assert.throws(()=>validate(q));
   const r=structuredClone(fixture);r.routes=[];assert.throws(()=>validate(r));
 });
 await check("fresh project gets 18 frames, three pages, 4 non-destructive native component sets, text and 2 flows",async()=>{
   const g=mock();const r=await runImport(fixture);
   assert.deepEqual(r,{screens:18,boards:1,labels:19,reactions:routes.length*2,startPointsOK:true,overlays:0,nativeSets:4});
   assert.equal(g.root.children.length,3);assert.equal(g.currentPage.flowStartingPoints.length,2);
   assert(g.fonts.includes("Semi Bold"));
   const kit=g.root.children[2].children.find(n=>n.name==="Native UI Kit / Light");
   const sets=kit.children.filter(n=>n.type==="COMPONENT_SET");
   assert.equal(sets.length,2);assert.equal(sets[0].children.length,4);
   const from=g.currentPage.children.find(n=>n.name.startsWith("S01_Register · Light"));
   const nav=from.children.find(n=>n.name.includes("открыть проекты"));
   assert.equal(g.byId.get(nav.reactions[0].actions[0].destinationId).name.split(" · ")[0],"S02_Home");
   const regTheme=from.children.find(n=>n.name.includes("Переключить тему"));
   assert(g.byId.get(regTheme.reactions[0].actions[0].destinationId).name.startsWith("S01_Register · Dark"));
   const home=g.currentPage.children.find(n=>n.name.startsWith("S02_Home · Light"));
   const toggle=home.children.find(n=>n.name.includes("Переключить тему"));assert(g.byId.get(toggle.reactions[0].actions[0].destinationId).name.startsWith("S02_Home · Dark"));
   const firstLabel=from.children.find(x=>x.type==="TEXT");assert.equal(firstLabel.characters,"НАБЕРЕЖНАЯ");
   await assert.rejects(runImport(fixture),/пустой страницей/);assert.equal(g.root.children.length,3);
 });
 await check("occupied file left completely unchanged",async()=>{
   const g=mock();g.createFrame().name="Existing content";
   await assert.rejects(runImport(fixture),/пустой страницей/);
   assert.equal(g.root.children.length,1);assert.equal(g.currentPage.name,"Page 1");assert.equal(g.currentPage.children[0].name,"Existing content");
 });
 await check("incompatible page start API produces manual fallback only",async()=>{
   mock({noStarts:true});const out=await runImport(fixture);
   assert.equal(out.startPointsOK,false);assert.equal(out.screens,18);
 });
 await check("failed interaction removes only generated content and restores original name",async()=>{
   const g=mock({failOnReaction:3});
   await assert.rejects(runImport(fixture),/injected reaction failure/);
   assert.equal(g.root.children.length,1);assert.equal(g.currentPage.name,"Page 1");assert.equal(g.currentPage.children.length,0);
 });
 await check("export confirmation reacts as an overlay with CLOSE",async()=>{
   const g=mock();const q=structuredClone(fixture);
   q.routes.push({from:"S08_Export",to:"ExportDone",kind:"overlay",label:"Экспортировать",box:[1172,680,220,48]});
   const r=await runImport(q);assert.equal(r.overlays,2);
   const s=g.currentPage.children.find(n=>n.name.startsWith("S08_Export · Light"));
   const a=s.children.find(n=>n.name==="Hotspot / Экспортировать").reactions[0].actions[0];
   assert.equal(a.navigation,"OVERLAY");
   const close=g.byId.get(a.destinationId).children.find(x=>x.name==="Hotspot / Закрыть");
   assert.equal(close.reactions[0].actions[0].type,"CLOSE");
 });
 const built=path.join(__dirname,"Rakurs-Figma-Pack.json");
 if(fs.existsSync(built)) await check("delivered pack imports end to end under the same API mock",async()=>{
   const g=mock();const p=JSON.parse(fs.readFileSync(built,"utf8"));const r=await runImport(p);
   assert.equal(r.screens,18); assert(r.boards>=26);assert(r.labels>100);assert.equal(g.root.children.length,3);
   for(const t of THEMES) {
     const f=g.currentPage.children.find(n=>n.name.startsWith("S01_Register · "+t));
     const h=f.children.find(x=>x.name==="Hotspot / Переключить тему");
     assert(h && h.width>0 && h.height>0);
     const d=g.byId.get(h.reactions[0].actions[0].destinationId);
     assert(d.name.startsWith("S01_Register · "+(t==="Light"?"Dark":"Light")));
   }
   for(const a of [...p.screens,...p.boards]) {
     assert.equal(a.unconvertedText,0);
     assert(!/<(?:svg:)?text\b/.test(a.svg));
   }
   for (const [i,a] of p.routes.entries()) {
     for (const b of p.routes.slice(i+1).filter(b=>b.from===a.from)) {
       const [x,y,w,h]=a.box,[u,v,s,t]=b.box;
       assert(!(Math.max(x,u)<Math.min(x+w,u+s)&&Math.max(y,v)<Math.min(y+h,v+t)), a.from+" overlapping click targets");
     }
   }
   assert(p.routes.some(r=>r.from==="S01_Register"&&r.to==="S02_Home"));
   assert(p.routes.some(r=>r.from==="S03_NewProject"&&r.to==="S04_Editor"));
   assert(p.routes.some(r=>r.from==="S04_Editor"&&r.to==="S08_Export"));
   assert(p.routes.some(r=>r.from==="S08_Export"&&r.to==="ExportDone"&&r.kind==="overlay"));
   console.log(JSON.stringify(r));
 });
 console.log(passed+" mock checks passed. This is not a Figma UI test.");
}
run().catch(e=>{console.error(e);process.exitCode=1;});
