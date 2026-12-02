"use strict";
(() => {
  const $ = id => document.getElementById(id), form=$("inputs");
  const numeric = ["panels","width","height","heading","hem","repeat","shift","roll","initial","anchor"];
  const fmt = value => value.toLocaleString("en-GB",{maximumFractionDigits:5});
  const id = value => "P"+String(value).padStart(2,"0");
  let job,plan,checked;
  function plannedStarts(){return [...plan.cuts].sort((a,b)=>a.panel-b.panel).map(c=>c.start);}
  function auditStatus(){
    checked=null;delete job.chalkStarts;
    $("auditBody").hidden=!$("audit").checked;
    $("save").disabled=$("print").disabled=!plan;
    $("markDrawing").replaceChildren();$("markIssues").replaceChildren();
    if(!$("audit").checked || !plan)return;
    const tokens=$("marks").value.trim().split(/\s+/);
    try{
      const starts=tokens.map(t=>/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(t)?Number(t):NaN);
      checked=Chalk.check(job,starts,Curtain);job.chalkStarts=starts;
    }catch(err){
      $("markStatus").textContent=err.message;$("markStatus").className="conflict";
      $("save").disabled=$("print").disabled=$("saveMarks").disabled=true;return;
    }
    $("saveMarks").disabled=false;
    $("markStatus").textContent=checked.ok?"Marks verified · headings, joins and roll fit.":"Chalk marks conflict · check before cutting.";
    $("markStatus").className=checked.ok?"pass":"conflict";
    for(const v of checked.violations){
      const li=document.createElement("li"),signed=v.difference>0?"+"+fmt(v.difference):fmt(v.difference||0);
      if(v.kind==="heading")li.textContent="P01 heading is "+signed+" mm from target phase.";
      if(v.kind==="join")li.textContent=id(v.from)+" → "+id(v.to)+" · next left phase minus preceding right = "+signed+" mm (shortest offset).";
      if(v.kind==="overrun")li.textContent=id(v.panel)+" extends "+fmt(v.amount)+" mm past the usable roll.";
      if(v.kind==="overlap")li.textContent=id(v.from)+" and "+id(v.to)+" overlap by "+fmt(v.amount)+" mm.";
      $("markIssues").append(li);
    }
    $("markDrawing").innerHTML=ClothProof.svg(job,checked);
  }
  function inputJob() {
    const j = {format:Curtain.base.format, motif:$("motif").value};
    for (const key of ["name","match",...numeric]) {
      const el = form.elements[key]; j[key]=numeric.includes(key)?el.valueAsNumber:el.value;
    }
    if (j.match !== "custom" && !Number.isFinite(j.shift)) j.shift=0;
    return j;
  }
  function update() {
    job=inputJob();
    $("shiftLabel").hidden=job.match!=="custom";
    $("title").textContent=job.name||"Untitled job";
    try {
      plan=Curtain.solve(job); $("valid").hidden=false; $("error").hidden=true;
      $("save").disabled=$("print").disabled=false;
    } catch(e) {
      plan=null;$("valid").hidden=true;$("error").hidden=false;$("error").textContent=e.message;
      $("save").disabled=$("print").disabled=true;return;
    }
    const p=plan;
    $("drawing").innerHTML=ClothProof.svg(job,p);
    $("proofCaption").textContent=fmt(p.flatWidth)+" × "+fmt(job.height)+" mm · hanging order · schematic motif";
    $("fitTag").textContent=p.fit?"Fits this roll":"Roll too short";$("fitTag").classList.toggle("short",!p.fit);
    $("fitmsg").textContent=p.fit?"":"Planning only. Obtain "+fmt(p.shortage)+" mm more usable cloth before cutting.";
    $("used").innerHTML=fmt(p.used)+' <small>mm</small>';$("gaps").innerHTML=fmt(p.gapTotal)+' <small>mm</small>';
    $("tailLabel").textContent=p.fit?"Uncut tail":"Shortfall";$("tail").innerHTML=fmt(p.fit?p.tail:p.shortage)+' <small>mm</small>';
    $("stockFacts").textContent="Usable roll "+fmt(job.roll)+" mm · repeat "+fmt(job.repeat)+" mm · roll-start phase "+fmt(job.initial)+" mm · first heading phase "+fmt(job.anchor)+" mm · heading / bottom turnover "+fmt(job.heading)+" / "+fmt(job.hem)+" mm.";
    const straight=Curtain.solve({...job,match:"straight"});
    $("comparison").textContent="Each raw drop "+fmt(p.rawLength)+" mm. Hanging-order cuts require "+fmt(p.hangingOrderUsed)+" mm; same job with a straight match requires "+fmt(straight.used)+" mm.";
    $("cuts").innerHTML=p.cuts.map(c=>"<tr>"+[c.cut,id(c.panel),fmt(c.gap),fmt(c.start),fmt(c.end),fmt(c.fold),fmt(c.bottomFold)].map(v=>"<td>"+v+"</td>").join("")+"</tr>").join("");
    $("step").textContent="Edge offset "+fmt(p.shift)+" mm";
    $("seams").innerHTML=p.seams.map(s=>"<span>"+id(s.from)+" → "+id(s.to)+" · "+fmt(s.right)+" = "+fmt(s.left)+" mm</span>").join("")||"<span>Single width · no joins</span>";
    auditStatus();
  }
  function load(j,example="") {
    Curtain.solve(j);
    if (j.chalkStarts!==undefined) Chalk.check(j,j.chalkStarts,Curtain);
    $("audit").checked=Array.isArray(j.chalkStarts);$("marks").value=(j.chalkStarts||[]).join(" ");
    $("example").value=example; $("motif").value=j.motif;
    for(const key of ["name","match",...numeric]) form.elements[key].value=j[key] ?? 0;
    update();
  }
  function download(data,type,ext) {
    const a=document.createElement("a"), url=URL.createObjectURL(new Blob([data],{type}));
    a.href=url;a.download=(job.name.replace(/[^a-z0-9-]+/gi,"-").slice(0,70)||"curtain")+"."+ext;
    a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  $("example").onchange=e=>{if(e.target.value) load(Curtain.examples[e.target.value],e.target.value);$("notice").textContent="";};
  function changed(){ $("example").value="";$("notice").textContent="";update(); }
  form.addEventListener("input",changed);form.addEventListener("submit",e=>e.preventDefault());$("motif").onchange=changed;
  $("save").onclick=()=>download(JSON.stringify(job,null,2)+"\n","application/json","json");
  $("audit").onchange=()=>{if($("audit").checked && !$("marks").value.trim())$("marks").value=plannedStarts().join(" ");auditStatus();};
  $("resetMarks").onclick=()=>{$("marks").value=plannedStarts().join(" ");auditStatus();};
  $("marks").oninput=auditStatus;
  $("saveMarks").onclick=()=>download(ClothProof.svg(job,checked),"image/svg+xml","checked.svg");
  $("svg").onclick=()=>download(ClothProof.svg(job,plan),"image/svg+xml","svg");
  $("print").onclick=()=>window.print();$("open").onclick=()=>$("file").click();
  $("file").onchange=async e=>{
    const f=e.target.files[0];e.target.value="";
    if(!f)return;
    try{ if(f.size>65536) throw Error("Job file exceeds 64 KiB.");load(JSON.parse(await f.text()));$("notice").textContent="Opened "+f.name+"."; }
    catch(err){$("notice").textContent="Could not open job. "+err.message;}
  };
  load(Curtain.examples.studio,"studio");
})();
