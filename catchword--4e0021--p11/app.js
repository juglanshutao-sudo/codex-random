"use strict";
const cases = globalThis.CatchwordCases, logic = globalThis.CatchwordEngine;
const byId = id => document.getElementById(id);
const KEY = "catchword-ferry-papers-v1";
const leafName = (c,id) => c.sheets[Math.floor(id/2)].name + " " + (id%2 ? "β" : "α");
const leafData = (c,id) => c.sheets[Math.floor(id/2)].leaves[id%2];
function fresh(c) {
  return {board:c.start.map(p=>({...p})),selected:c.start[0].sheet,inside:false,cited:[],witness:null,filed:false};
}
function validFinding(c,s) {
  const order=logic.leaves(s.board);
  return c.clues.every(r=>logic.fits(r,order)) && s.witness!==null &&
    logic.fits(c.witnesses[s.witness].claim,order) && logic.supports(c,s.cited,s.witness);
}
function unpack(raw) {
  if (!raw || raw.version!==1 || !cases.some(c=>c.id===raw.active) || !raw.entries) throw Error("Unrecognized casebook.");
  const clean={version:1,active:raw.active,entries:{}};
  for (const c of cases) {
    const s=raw.entries[c.id], n=c.sheets.length;
    if (!s || !Array.isArray(s.board) || s.board.length!==n ||
      s.board.some(p=>!p || !Number.isInteger(p.sheet) || p.sheet<0 || p.sheet>=n || ![0,1].includes(p.flip)) ||
      new Set(s.board.map(p=>p.sheet)).size!==n || !s.board.some(p=>p.sheet===s.selected) ||
      typeof s.inside!=="boolean" || typeof s.filed!=="boolean" || ![0,1,null].includes(s.witness) ||
      !Array.isArray(s.cited) || s.cited.length>2 || new Set(s.cited).size!==s.cited.length ||
      s.cited.some(i=>!Number.isInteger(i) || i<0 || i>=c.clues.length)) throw Error("Damaged or incomplete casebook.");
    const entry={board:s.board.map(p=>({sheet:p.sheet,flip:p.flip})),selected:s.selected,inside:s.inside,cited:[...s.cited],witness:s.witness,filed:s.filed};
    if(entry.filed && !validFinding(c,entry)) throw Error("A filed reconstruction could not be verified.");
    clean.entries[c.id]=entry;
  }
  return clean;
}
let book={version:1,active:cases[0].id,entries:Object.fromEntries(cases.map(c=>[c.id,fresh(c)]))};
let saveText="Saved in this browser", recovered=false;
try {
  const saved=localStorage.getItem(KEY);
  if (saved!==null) book=unpack(JSON.parse(saved));
} catch {recovered=true;saveText="Browser save unavailable or unreadable";}
function save() {
  try {localStorage.setItem(KEY,JSON.stringify(book));saveText="Saved in this browser";}
  catch {saveText="Browser save unavailable · export in Casebook";}
  byId("save-status").textContent=saveText;
}
const current=()=>cases.find(c=>c.id===book.active);
const entry=()=>book.entries[book.active];
function announce(text){byId("message").textContent=text;}
function page(c,id,side) {
  const l=leafData(c,id),mark=side==="recto"?l.signature:l.catchword;
  return '<article class="page"><div class="pageid">'+leafName(c,id)+' · '+side+'</div><h3>'+l.title+'</h3><p class="passage">'+l[side]+'</p><div class="footmark">'+
    (mark?'<span>'+(side==="recto"?"Signature":"Catchword")+'</span><b>'+mark+'</b>':'<span>·</span>')+'</div></article>';
}
function paintDesk() {
  const c=current(),s=entry(),depth=s.board.findIndex(p=>p.sheet===s.selected),p=s.board[depth],first=2*p.sheet+p.flip,mate=first^1;
  byId("sheet-name").textContent=c.sheets[p.sheet].name+" bifolium";
  byId("spread").innerHTML=s.inside ? page(c,first,"verso")+page(c,mate,"recto") : page(c,mate,"verso")+page(c,first,"recto");
  byId("face-state").textContent=(s.inside?"Inside":"Outside")+" face · leaves joined at fold";
  byId("turn").setAttribute("aria-label","Turn sheet to "+(s.inside?"outside":"inside")+" face");
  byId("slots").innerHTML=s.board.map((q,i)=>'<button class="slot" data-sheet="'+q.sheet+'" aria-pressed="'+(q.sheet===s.selected)+'"><strong>'+c.sheets[q.sheet].name+
    '</strong><small>'+(i===0?"outer":i===s.board.length-1?"inner":"depth "+(i+1))+' · '+(q.flip?"β":"α")+' first</small></button>').join("");
  byId("outward").disabled=depth===0;byId("inward").disabled=depth===s.board.length-1;
  byId("order").innerHTML=logic.leaves(s.board).map((id,i)=>'<span class="token '+(Math.floor(id/2)===p.sheet?'current':'')+'" title="Leaf '+(i+1)+'">'+leafName(c,id)+'</span>').join("");
}
function paintFile() {
  const c=current(),s=entry();
  byId("clues").innerHTML=c.clues.map((cl,i)=>'<div class="row"><label><input type="checkbox" value="'+i+'" '+(s.cited.includes(i)?"checked":"")+
    '><span><span class="kind">'+(cl.kind==="text"?"Textual observation":cl.kind==="signature"?"Material · Signature":"Material · Catchword")+'</span><strong>'+cl.title+
    '</strong><p>'+cl.note+'</p></span></label><details><summary>Inspection hint</summary><p>'+cl.hint+'</p></details></div>').join("");
  byId("witnesses").innerHTML=c.witnesses.map((w,i)=>'<label class="witness"><input type="radio" name="witness" value="'+i+'" '+(s.witness===i?"checked":"")+
    '><span><strong>'+w.name+'</strong> <small>· '+w.role+'</small><p>“'+w.says+'”</p></span></label>').join("");
  paintResolution();
}
function paintResolution() {
  const c=current(),s=entry();
  byId("resolution").innerHTML=s.filed?'<div class="resolution"><span class="eyebrow">Filed in the casebook</span><h3>'+c.witnesses[s.witness].name+'’s account holds.</h3><p>'+c.resolution+'</p></div>':"";
}
function render() {
  const c=current();
  byId("place").textContent="Dossier "+c.roman+" · "+c.place+" · "+c.date;
  byId("title").textContent=c.title;byId("premise").textContent=c.premise;
  byId("dossier").value=c.id;byId("save-status").textContent=saveText;announce("");
  paintDesk();paintFile();
}
function alter() {entry().filed=false;paintResolution();announce("");save();}
byId("dossier").innerHTML=cases.map(c=>'<option value="'+c.id+'">'+c.roman+' · '+c.place+'</option>').join("");
byId("dossier").addEventListener("change",ev=>{book.active=ev.target.value;save();render();});
byId("slots").addEventListener("click",ev=>{
  const btn=ev.target.closest("button");if(!btn)return;
  entry().selected=Number(btn.dataset.sheet);paintDesk();save();
  byId("slots").querySelector('[data-sheet="'+entry().selected+'"]').focus({preventScroll:true});
});
byId("turn").onclick=()=>{entry().inside=!entry().inside;paintDesk();save();};
byId("reverse").onclick=()=>{const s=entry();s.board.find(p=>p.sheet===s.selected).flip^=1;paintDesk();alter();};
function move(delta) {
  const s=entry(),i=s.board.findIndex(p=>p.sheet===s.selected),j=i+delta;
  if(j<0||j>=s.board.length)return;
  [s.board[i],s.board[j]]=[s.board[j],s.board[i]];paintDesk();alter();
  if(byId(delta<0?"outward":"inward").disabled) byId(delta<0?"inward":"outward").focus({preventScroll:true});
}
byId("outward").onclick=()=>move(-1);byId("inward").onclick=()=>move(1);
byId("clues").onchange=ev=>{
  const control=ev.target;if(control.type!=="checkbox")return;
  const s=entry(),i=Number(control.value);
  if(control.checked && s.cited.length===2){control.checked=false;announce("Two citations are already marked. Uncheck an observation to exchange it.");return;}
  s.cited=control.checked?[...s.cited,i]:s.cited.filter(j=>j!==i);alter();
};
byId("witnesses").onchange=ev=>{entry().witness=Number(ev.target.value);alter();};
function testFolds() {
  const c=current(),s=entry(),order=logic.leaves(s.board);
  const bad=c.clues.find(cl=>!logic.fits(cl,order));
  if(bad){announce("These folds conflict with “"+bad.title+"”. Read its observation and inspect the two leaves.");return false;}
  announce("The folds agree with all surviving observations. You can now test the witnesses against your citations.");return true;
}
byId("test").onclick=testFolds;
byId("file").onclick=()=>{
  const c=current(),s=entry();if(!testFolds())return;
  if(s.witness===null){announce("Choose the witness whose account follows from this gathering.");return;}
  if(!logic.fits(c.witnesses[s.witness].claim,logic.leaves(s.board))){announce("That witness places the two passages in the opposite order to your gathering. Re-read both accounts.");return;}
  if(s.cited.length!==2 || s.cited.filter(i=>c.clues[i].kind==="text").length!==1){announce("Cite exactly one material observation and one textual observation.");return;}
  if(!logic.supports(c,s.cited,s.witness)){announce("Those two citations still permit the other witness’s order. Check which physical mark, together with the text, rules it out.");return;}
  s.filed=true;save();announce("");paintResolution();byId("resolution").scrollIntoView({block:"nearest"});
};
function dialog(html) {
  byId("modal-body").innerHTML=html;
  byId("modal-body").querySelector("h2").id="modal-heading";
  if(!byId("modal").open)byId("modal").showModal();
}
byId("guide").onclick=()=>dialog('<span class="eyebrow">Reader’s field guide</span><h2>Working with a gathering</h2><h3>Inspect both faces</h3><p>A bifolium is a folded sheet with two connected leaves. Each leaf has a front (recto) and a back (verso). Select a sheet in the tray and use <b>Turn sheet</b> to inspect its other two faces. The Greek letters are shelf labels.</p><h3>Test a proposed order</h3><p>The outermost sheet supplies the first and last leaves. Move another sheet inward to nest its two leaves between them. <b>Reverse fold</b> exchanges which of the sheet’s two leaves comes first. Reading order starts at the left of the strip below the tray.</p><h3>Read the evidence</h3><p>A signature such as F ii marks the second leaf in gathering F. A printed catchword at the foot of a verso anticipates the first word on the following recto. Identical opening words leave more than one possibility.</p><h3>File a finding</h3><p>Choose the witness whose printed sequence survives. Mark one physical observation and one textual observation that together exclude the rival account, even without the other clues. Use Tab and Enter or Space for all controls.</p>');
function showComparison() {
  const c=current(),s=entry(), citations=s.cited;
  if(citations.length!==2 || citations.filter(i=>c.clues[i].kind==="text").length!==1) {
    announce("To compare the two accounts, mark one material observation and one textual observation.");
    return;
  }
  const results=logic.compareReadings(c,citations,s.board);
  const body=results.map(({count,order},i)=>{
    const w=c.witnesses[i];
    if(!count)return '<section class="alternative"><h3>'+w.name+'</h3><p>No binding that fits both citations places the passages in this order.</p></section>';
    const claim=w.claim;
    const titles=[claim.leaf,claim.later].map(id=>'<b>'+leafData(c,id).title+'</b> (leaf '+(order.indexOf(id)+1)+')');
    const strip=order.map(id=>'<span class="token">'+leafName(c,id)+'</span>').join("");
    const missed=c.clues.filter(cl=>!logic.fits(cl,order));
    const other=missed.length?'Still at odds with '+missed.map(cl=>'“'+cl.title+'”').join(', ')+'.':'Agrees with every surviving observation.';
    return '<section class="alternative"><h3>'+w.name+'</h3><p>'+count+' compatible '+(count===1?'binding':'bindings')+'.</p><details><summary>Examine one possible binding</summary><p>'+titles[0]+' precedes '+titles[1]+'.</p><div class="example-order">'+strip+'</div><p class="example-note">'+other+'</p></details></section>';
  }).join("");
  dialog('<span class="eyebrow">Evidence comparison</span><h2>Two readings of the papers</h2><p>Using “'+c.clues[citations[0]].title+'” and “'+c.clues[citations[1]].title+'”. Each example keeps as many leaves as possible in their positions on your table.</p>'+body);
}

byId("compare").onclick=showComparison;
function showBook(note="") {
  dialog('<span class="eyebrow">The Ferry Papers</span><h2>Your casebook</h2>'+cases.map(c=>'<div class="bookrow"><span>'+c.title+'</span><span>'+(book.entries[c.id].filed?"Filed":"Open")+'</span></div>').join("")+
  '<div class="filetools"><button id="download">Export casebook</button><button id="upload">Open saved file</button></div><p>Export a portable JSON copy of your folds, citations and findings. Opening a file replaces the casebook on this device.</p><p aria-live="polite" id="book-note"></p>');
  byId("book-note").textContent=note;
  byId("download").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(book,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="catchword-casebook.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
  byId("upload").onclick=()=>byId("import-file").click();
}
byId("files").onclick=()=>showBook();
byId("import-file").onchange=async ev=>{
  const f=ev.target.files[0];ev.target.value="";if(!f)return;
  try{if(f.size>65536)throw Error();const restored=unpack(JSON.parse(await f.text()));book=restored;save();render();showBook("Casebook opened.");}
  catch{showBook("This file could not be verified. Your existing folds and findings are still available.");}
};
render();if(recovered)announce("The previous browser save could not be opened. A fresh table is ready. You can restore an exported file from Casebook.");
