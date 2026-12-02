(function (){
  'use strict';
  const model=window.FolioModel;
  const $=id=>document.getElementById(id);
  const media=matchMedia("(prefers-reduced-motion: reduce)");
  const controls=["density","angle","travel","phase"];
  const storageKey="moire-folio-proofs-v1";
  let current=model.initial(model.studies[0]), layer="both", playing=!media.matches, drag=null, last=0, request=0, timer, draft;
  const art=$("art"), motion=$("motion");
  let zoomed=false;
  function notify(message) {
    $("notice").textContent=message;clearTimeout(timer);timer=setTimeout(()=>$("notice").textContent="",3500);
  }
  function proofs() {
    try {
      const items=JSON.parse(localStorage.getItem(storageKey)||"[]");
      return Array.isArray(items)?items.filter(p=>p && typeof p.name==="string" && model.clean(p.recipe)):[];
    } catch {return [];}
  }
  function refreshCount(){$("count").textContent=proofs().length;}
  function drawing() {
    art.style.background=model.get(current.study).colors[0];
    art.innerHTML=model.combined(current);
    art.querySelector("svg").removeAttribute("aria-hidden");
    applyLayer();
    applyZoom();
  }
  function applyZoom() {
    art.querySelector("svg").setAttribute("viewBox",zoomed?"225 137.5 450 275":"0 0 900 550");
    $("zoom").setAttribute("aria-pressed",String(zoomed));
  }
  $("zoom").addEventListener("click",()=>{zoomed=!zoomed;applyZoom();});
  function applyLayer() {
    for(const k of ["a","b"]) art.querySelector("#"+k+"-"+current.study).style.display=layer==="both"||layer===k?"":"none";
    document.querySelectorAll("[data-layer]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.layer===layer));
  }
  function paintPose() {
    art.querySelector("#b-"+current.study).setAttribute("transform",model.transform(current,1));
    showControl("phase");
  }
  function showControl(key) {
    const field=$(key), value=Math.min(+field.max,Math.round(current[key]));
    field.value=value;
    const suffix={angle:"°",phase:"°",travel:" mm",density:""}[key];
    $(key+"-out").textContent=(key==="travel"?(current.travel*.2).toFixed(1):value)+suffix;
    field.setAttribute("aria-valuetext",$(key+"-out").textContent);
    field.style.setProperty("--fill",((value-field.min)/(field.max-field.min)*100)+"%");
  }
  function fullUpdate() {
    const study=model.get(current.study), index=model.studies.indexOf(study);
    $("study-title").textContent=study.title;
    $("study-info").textContent=study.family;
    $("serial").textContent="STUDY "+study.mark;
    $("sheet-code").textContent="MF–0"+(index+1)+"  /  180 × 110 MM";
    $("inks").innerHTML=study.inks.map((name,i)=>'<span><i class="dot" style="background:'+study.colors[i+1]+'"></i>'+name+'</span>').join("");
    drawing();controls.forEach(showControl);
    document.querySelectorAll("[data-study]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.study===study.id));
  }
  function frame(time) {
    request=0;
    if(!playing||document.hidden)return;
    if(last)current.phase=model.cycle(current.phase+(time-last)*.016);
    last=time;paintPose();request=requestAnimationFrame(frame);
  }
  function setMotion(value) {
    playing=value;last=0;
    cancelAnimationFrame(request);request=0;
    motion.innerHTML=(playing?'<svg viewBox="0 0 14 14"><path d="M2 1h3.5v12H2zm6.5 0H12v12H8.5z"/></svg>Pause motion':'<svg viewBox="0 0 14 14"><path d="M2 1l11 6-11 6z"/></svg>Play motion');
    if(playing&&!document.hidden) request=requestAnimationFrame(frame);
  }
  function choose(recipe) {
    layer="both";zoomed=false;current={...recipe};fullUpdate();
  }
  const gallery=$("gallery");
  for(const [i,s] of model.studies.entries()){
    const b=document.createElement("button");b.className="study-tile";b.dataset.study=s.id;
    b.innerHTML='<span class="thumb">'+model.combined(model.initial(s),true)+'</span><span class="tile-copy"><span class="tile-num">PLATE 0'+(i+1)+'</span><span class="tile-title">'+s.title+'</span></span><svg class="tile-arrow" viewBox="0 0 20 20" aria-hidden="true"><path d="M4 15 15 4M5 4h10v10"/></svg>';
    b.addEventListener("click",()=>choose(model.initial(s)));gallery.append(b);
  }
  fullUpdate();setMotion(playing);refreshCount();
  media.addEventListener("change",e=>{if(e.matches)setMotion(false);});
  document.addEventListener("visibilitychange",()=>setMotion(playing));
  motion.addEventListener("click",()=>setMotion(!playing));
  controls.forEach(key=>$(key).addEventListener("input",()=>{
    if(key==="phase")setMotion(false);
    current[key]=Number($(key).value);
    if(key==="density")drawing();else paintPose();
    showControl(key);
  }));
  document.querySelectorAll("[data-layer]").forEach(b=>b.addEventListener("click",()=>{layer=b.dataset.layer;applyLayer();}));
  $("reset").addEventListener("click",()=>{setMotion(false);choose(model.initial(model.get(current.study)));notify("Study settings restored.");});
  art.addEventListener("pointerdown",e=>{
    if(!e.isPrimary||e.button!==0)return;
    drag={id:e.pointerId,x:e.clientX,phase:current.phase};
    art.setPointerCapture(e.pointerId);setMotion(false);
  });
  art.addEventListener("pointermove",e=>{
    if(!drag||drag.id!==e.pointerId)return;
    current.phase=model.cycle(drag.phase+360*(e.clientX-drag.x)/art.clientWidth);paintPose();
  });
  for(const type of ["pointerup","pointercancel","lostpointercapture"])art.addEventListener(type,e=>{if(drag?.id===e.pointerId)drag=null;});
  art.addEventListener("keydown",e=>{
    if(!["ArrowLeft","ArrowRight"].includes(e.key))return;
    e.preventDefault();setMotion(false);
    current.phase=model.cycle(current.phase+(e.key==="ArrowLeft"?-1:1)*(e.shiftKey?10:1));paintPose();
  });
  document.querySelectorAll("dialog .close").forEach(b=>b.addEventListener("click",()=>b.closest("dialog").close()));
  const nameField=$("proof-name");
  const nameError=$("name-error");
  function validateName() {
    const message=nameField.value.trim()?"":"Enter a name with at least one visible character.";
    nameField.setCustomValidity(message);
    nameField.setAttribute("aria-invalid",String(Boolean(message)));
    nameError.textContent=message;
  }
  nameField.addEventListener("input",validateName);
  nameField.addEventListener("invalid",validateName);
  $("save").addEventListener("click",()=>{
    setMotion(false);draft={...current};
    $("proof-name").value=model.get(draft.study).title+" · "+Math.round(draft.phase)+"°";
    validateName();
    $("save-dialog").showModal();$("proof-name").focus();$("proof-name").select();
  });
  $("save-form").addEventListener("submit",e=>{
    e.preventDefault();const name=$("proof-name").value.trim();
    if(!name){validateName();nameField.reportValidity();return;}
    try {const items=proofs();items.unshift({name,recipe:draft});localStorage.setItem(storageKey,JSON.stringify(items));}
    catch{nameError.textContent="Storage is unavailable. Close this window and export plates to keep your recipe.";return;}
    refreshCount();$("save-dialog").close();notify("Proof saved.");
  });
  const importFile=$("import-file"), importError=$("import-error");
  let importRequest=0;
  $("archive-dialog").addEventListener("close",()=>{importRequest++;});
  importFile.addEventListener("change",async()=>{
    const file=importFile.files[0];
    if(!file)return;
    const id=++importRequest;
    importError.textContent="";
    try {
      if(file.size>2*1024*1024)throw new Error("Choose an exported ZIP smaller than 2 MB, or its recipe.json.");
      const bytes=new Uint8Array(await file.arrayBuffer());
      const zip=bytes[0]===0x50 && bytes[1]===0x4b;
      if(!zip && bytes.length>8192)throw new Error("Choose a Moiré Folio recipe.json smaller than 8 KB.");
      const source=zip?extractPlateRecipe(bytes):new TextDecoder("utf-8",{fatal:true}).decode(bytes);
      let document;
      try {document=JSON.parse(source);} catch {throw new Error("The file could not be read as JSON. Choose an exported ZIP or its recipe.json.");}
      if(document?.format!=="moire-folio/1")throw new Error("Choose a recipe exported by Moiré Folio, version 1.");
      const recipe=model.clean(document.recipe);
      if(!recipe || !["density","angle","travel"].every(key=>Number.isInteger(document.recipe[key])))
        throw new Error("This recipe contains an unknown study or an invalid plate setting. Choose the original export.");
      if(document.width_mm!==180 || document.height_mm!==110 || document.paper!==model.get(recipe.study).colors[0])
        throw new Error("This recipe's paper differs from the named study. Choose the original export.");
      if(id!==importRequest || !$("archive-dialog").open)return;
      setMotion(false);choose(recipe);$("archive-dialog").close();
      notify("Exported proof opened at its saved phase.");
    } catch(error) {
      if(id!==importRequest)return;
      importError.textContent=error instanceof TypeError?"The file could not be decoded. Choose an exported ZIP or recipe.json.":error.message;
    } finally {
      if(id===importRequest)importFile.value="";
    }
  });
  $("archive").addEventListener("click",()=>{
    importError.textContent="";importFile.value="";
    const list=$("proofs");list.replaceChildren();const items=proofs();
    if(!items.length){const p=document.createElement("p");p.className="empty";p.textContent="Your saved proofs will appear here.";list.append(p);}
    for(const p of items) {
      const s=model.get(p.recipe.study), b=document.createElement("button");b.className="proof";
      const swatch=document.createElement("span");swatch.className="swatch";swatch.style.background=s.colors[0];
      const copy=document.createElement("span"), name=document.createElement("strong"), info=document.createElement("small");
      name.textContent=p.name;info.textContent=s.title+" · "+p.recipe.density+" rings · "+Math.round(p.recipe.phase)+"°";copy.append(name,info);b.append(swatch,copy);
      b.addEventListener("click",()=>{setMotion(false);choose(model.clean(p.recipe));$("archive-dialog").close();notify("Proof opened.");});list.append(b);
    }
    $("archive-dialog").showModal();
  });
  window.addEventListener("storage",refreshCount);
  $("export").addEventListener("click",()=>{
    setMotion(false);const s=model.get(current.study), r={...current};
    const bytes=makePlateArchive({"plate-a.svg":model.separation(r,0),"plate-b.svg":model.separation(r,1),"recipe.json":JSON.stringify({format:"moire-folio/1",paper:s.colors[0],width_mm:180,height_mm:110,recipe:r},null,2)+"\n"});
    const url=URL.createObjectURL(bytes), link=document.createElement("a");link.download="moire-folio-"+r.study+"-plates.zip";link.href=url;link.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
    notify("Exported both SVG plates and the recipe.");
  });
})();
