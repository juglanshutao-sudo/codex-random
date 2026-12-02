"use strict";
(() => {
  const by=id=>document.getElementById(id),source=by("source"),proof=by("proof"),status=by("status"),layers=by("layer");
  let plates=[],active=0,lastError=null;
  const key="blazon-block-source-v1";
  try{const saved=localStorage.getItem(key);if(saved!==null)source.value=saved;}catch{}
  function notice(message,error=false){status.textContent=message;status.classList.toggle("bad",error);}
  function selectRange(start,end){
    source.focus();source.setSelectionRange(start,end);
    const firstLine=source.value.slice(0,start).split("\n").length-1;
    source.scrollTop=Math.max(0,firstLine*20-40);by("numbers").scrollTop=source.scrollTop;
  }
  function allNodes(node){return [node,...node.children.flatMap(allNodes)];}
  function locate(line) {
    const n=allNodes(plates[active]).find(n=>n.line===line);
    if(n&&!lastError){layers.value=String(line);selectRange(n.start,n.end);notice(`Line ${n.line}, column ${n.col} · ${n.kind}`);}
  }
  function draw() {
    const plate=plates[active];
    if(!plate)return;
    const srclines=source.value.split("\n");
    by("plate-no").textContent=`Plate ${String(active+1).padStart(2,"0")} / ${String(plates.length).padStart(2,"0")}`;
    by("proof-name").textContent=plate.title;
    proof.innerHTML=Blazon.shield(plate);
    by("total").textContent=String(plates.length).padStart(2,"0");
    by("plates").replaceChildren(...plates.map((p,i)=>{
      const b=document.createElement("button");b.className="plate";b.setAttribute("aria-pressed",i===active);b.setAttribute("aria-label",`Plate ${i+1}, ${p.title}`);
      b.innerHTML=Blazon.shield(p,"thumbnail-"+i);
      b.querySelector("svg").setAttribute("aria-hidden","true");
      const txt=document.createElement("span"),num=document.createElement("small"),title=document.createElement("b");
      num.textContent=String(i+1).padStart(2,"0");title.textContent=p.title;txt.append(num,title);b.append(txt);
      b.onclick=()=>{active=i;draw();source.scrollTop=Math.max(0,(p.line-1)*20);by("numbers").scrollTop=source.scrollTop;by("plates").children[i].focus({preventScroll:true});};
      return b;
    }));
    const nodes=allNodes(plate);
    by("inks").replaceChildren(...[...new Set(nodes.map(n=>n.ink).filter(ink=>Object.hasOwn(Blazon.inks,ink)))].map(ink=>{
      const item=document.createElement("li"),chip=document.createElement("i");chip.style.background=Blazon.inks[ink];item.append(chip,ink);return item;
    }));
    layers.replaceChildren(new Option("Select a source line…",""),...nodes.map(n=>new Option(`${n.line} · ${srclines[n.line-1].trim()}`,String(n.line))));
  }
  function compile(save=true) {
    by("numbers").textContent=source.value.split("\n").map((_,i)=>i+1).join("\n");
    by("numbers").scrollTop=source.scrollTop;
    if(save){try{localStorage.setItem(key,source.value);}catch{}}
    try{
      const parsed=Blazon.parse(source.value);lastError=null;plates=parsed;active=Math.min(active,plates.length-1);
      draw();notice(`Ready to print · ${plates.length} ${plates.length===1?"plate":"plates"}`);
      by("error-jump").hidden=true;by("export").disabled=false;layers.disabled=false;
    }catch(e){
      lastError=e;
      notice(`Line ${e.line}, column ${e.column} · ${e.message}${plates.length?" Showing the previous proof.":""}`,true);
      by("error-jump").hidden=false;by("export").disabled=true;layers.disabled=true;
      for(const b of by("plates").children)b.disabled=true;
    }
  }
  source.addEventListener("input",()=>compile());source.addEventListener("scroll",()=>{by("numbers").scrollTop=source.scrollTop;});
  proof.addEventListener("click",e=>{if(!lastError){const el=e.target.closest("[data-line]");if(el)locate(Number(el.dataset.line));}});
  layers.addEventListener("change",()=>{if(layers.value)locate(Number(layers.value));});
  by("error-jump").onclick=()=>{
    if(!lastError)return;
    const lines=source.value.split("\n"),i=lastError.line-1,start=lines.slice(0,i).reduce((s,l)=>s+l.length+1,0)+(lastError.column-1);
    const word=source.value.slice(start).match(/^\S+/)?.[0]??"";selectRange(start,start+word.length);
  };
  function download(data,name,type){
    const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
  }
  by("save").onclick=()=>download(source.value,"roll.blz","text/plain;charset=utf-8");
  by("export").onclick=()=>download(Blazon.atlas(source.value),"roll.svg","image/svg+xml");
  by("open").addEventListener("change",async e=>{
    const file=e.target.files[0];if(!file)return;
    try{
      if(file.size>8000000)throw new Error("Choose a file under 8 MB.");
      let content=await file.text();
      if(/\.svg$/i.test(file.name)||content.trimStart().startsWith("<")){
        const doc=new DOMParser().parseFromString(content,"image/svg+xml");
        const root=doc.documentElement,meta=Array.from(root.children).find(el=>el.localName==="metadata"&&el.getAttribute("data-format")==="blazon-block-1");
        if(root.localName!=="svg"||!meta)throw new Error("This SVG has no Blazon Block source.");
        content=meta.textContent;
      }
      if(content.length>100000)throw new Error("Choose a source under 100,000 characters.");
      active=0;source.value=content;source.scrollTop=0;compile();
    }catch(err){notice(err.message,true);}
    finally{e.target.value="";}
  });
  compile(false);
})();
