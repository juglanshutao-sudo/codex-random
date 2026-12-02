"use strict";
const el=id=>document.getElementById(id);
const mk=(tag,txt)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;return n;};
let input, poems, view="100";
const visible=()=>view==="both"?poems:poems.filter(p=>String(p.rule)===view);
function inspect(line,button){
  document.querySelectorAll(".line[aria-pressed=true]").forEach(b=>b.setAttribute("aria-pressed","false"));
  button.setAttribute("aria-pressed","true");
  const text=input.source;
  let a=line.start, b=line.end;
  while(a>0 && !/[.!?\n]/.test(text[a-1])) a--;
  while(b<text.length && !/[.!?\n]/.test(text[b])) b++;
  if(b<text.length)b++;
  const p=mk("p");
  p.append(text.slice(a,line.start),mk("mark",text.slice(line.start,line.end)),text.slice(line.end,b));
  el("trace").replaceChildren(mk("h3","Source words "+line.first+"–"+line.last+" · spine at word "+line.word+", character "+(line.offset+1)),p);
}
function render(){
  el("trace").replaceChildren();
  el("pages").replaceChildren();
  for(const poem of visible()){
    const sheet=mk("article"), head=mk("div");
    sheet.className="sheet";head.className="folio";
    head.append(mk("h2",poem.name),mk("div",poem.rule+"% rule"));
    sheet.append(head);
    if(poem.lines){
      const box=mk("div"), group=mk("div");box.className="poem-scroll";group.className="poem";
      const width=Math.max(...poem.lines.map(l=>Array.from(l.before).length));
      const right=Math.max(...poem.lines.map(l=>Array.from(l.after).length));
      sheet.style.setProperty("--print-size",Math.min(14,700/(width+right+3))+"pt");
      for(const line of poem.lines){
        const btn=mk("button");btn.type="button";btn.className="line";
        btn.setAttribute("aria-pressed","false");
        btn.append(" ".repeat(width-Array.from(line.before).length)+line.before,mk("b",line.mark),line.after);
        btn.addEventListener("click",()=>inspect(line,btn));group.append(btn);
      }
      box.append(group);sheet.append(box);
      const footer=mk("footer");footer.append(mk("span",poem.lines.length+" lines"),mk("span","Wings ≤ "+poem.wings));sheet.append(footer);
    } else {
      const fail=mk("p",Spine.failure(poem)+" Try another spine or a longer source.");fail.className="failure";sheet.append(fail);
    }
    el("pages").append(sheet);
  }
  document.querySelectorAll("[data-rule]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.rule===view)));
}
function setPoem(){
  try{
    const fresh=Spine.prepare(el("source").value,el("name").value);
    const wings=Number(el("wings").value);
    const next=[50,100].map(r=>({...Spine.compose(fresh,r,wings),wings}));
    input=fresh;poems=next;el("notice").textContent="";render();
  }catch(e){el("notice").textContent=e.message;return;}
}
el("work").addEventListener("submit",e=>{e.preventDefault();setPoem();});
el("work").addEventListener("input",()=>{el("notice").textContent="Draft changed. Set the poem to update the proof.";});
document.querySelectorAll("[data-rule]").forEach(b=>b.addEventListener("click",()=>{view=b.dataset.rule;render();}));
el("print").addEventListener("click",()=>window.print());
el("save").addEventListener("click",()=>{
  const file=visible().map(p=>p.name+"  /  "+p.rule+"%\n\n"+Spine.plain(p)).join("\n\n")+"\n";
  const href=URL.createObjectURL(new Blob([file],{type:"text/plain;charset=utf-8"}));
  const link=mk("a");link.href=href;link.download=input.name.toLowerCase()+"-proof.txt";link.click();
  setTimeout(()=>URL.revokeObjectURL(href),1500);
});
setPoem();
