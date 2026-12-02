"use strict";
const el=id=>document.getElementById(id);
const mk=(tag,txt)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;return n;};
let input, poems, view="100";
const visible=()=>view==="both"?poems:poems.filter(p=>String(p.rule)===view);
function inspect(poem,index,button){
  const line=poem.lines[index];
  document.querySelectorAll(".line[aria-pressed=true]").forEach(b=>b.setAttribute("aria-pressed","false"));
  button.setAttribute("aria-pressed","true");
  const text=input.source;
  let a=line.start, b=line.end;
  while(a>0 && !/[.!?\n]/.test(text[a-1])) a--;
  while(b<text.length && !/[.!?\n]/.test(text[b])) b++;
  if(b<text.length)b++;
  const p=mk("p");
  p.append(text.slice(a,line.start),mk("mark",text.slice(line.start,line.end)),text.slice(line.end,b));
  el("trace").replaceChildren(mk("h3","Line "+(index+1)+" · source words "+line.first+"–"+line.last+" · spine at word "+line.word+", character "+(line.offset+1)),p);
  const choices=Spine.choices(input,poem.rule,index+1);
  const at=choices.findIndex(p=>p.word===line.word && p.character===line.offset+1);
  const chooser=mk("div");chooser.className="chooser";
  const description=mk("span","Source occurrence "+(at+1)+" of "+choices.length);
  chooser.append(description);
  for(const [label,step] of [["Earlier",-1],["Later",1]]){
    const next=choices[at+step];
    const b=mk("button",label);b.type="button";b.disabled=!next;
    b.addEventListener("click",()=>{
      const made={...Spine.compose(input,poem.rule,poem.wings,next),wings:poem.wings};
      poems=poems.map(v=>v.rule===poem.rule?made:v);render();
      const target=el("pages").querySelector('[data-proof="'+poem.rule+'"] .line:nth-child('+(index+1)+')');
      target.click();
      const controls=el("trace").querySelectorAll("button:not(:disabled)");
      if(controls.length)controls[step===1?controls.length-1:0].focus();
    });
    chooser.append(b);
  }
  el("trace").append(chooser);
}
function render(){
  el("trace").replaceChildren();
  el("pages").replaceChildren();
  for(const poem of visible()){
    const sheet=mk("article"), head=mk("div");
    sheet.className="sheet";sheet.dataset.proof=poem.rule;sheet.style.setProperty("--title-size",Math.min(32,540/poem.name.length)+"pt");head.className="folio";
    head.append(mk("h2",poem.name),mk("div",poem.rule+"% rule"));
    sheet.append(head);
    if(poem.lines){
      const box=mk("div"), group=mk("div");box.className="poem-scroll";group.className="poem";
      const width=Math.max(...poem.lines.map(l=>Array.from(l.before).length));
      const right=Math.max(...poem.lines.map(l=>Array.from(l.after).length));
      sheet.style.setProperty("--print-size",Math.min(14,680/(width+right+3),330/poem.lines.length)+"pt");
      for(const [index,line] of poem.lines.entries()){
        const btn=mk("button");btn.type="button";btn.className="line";
        btn.setAttribute("aria-pressed","false");
        btn.append(" ".repeat(width-Array.from(line.before).length)+line.before,mk("b",line.mark),line.after);
        btn.addEventListener("click",()=>inspect(poem,index,btn));group.append(btn);
      }
      box.append(group);sheet.append(box);
      const footer=mk("footer");footer.append(mk("span",poem.lines.length+" lines"+(poem.pin?" · anchored at word "+poem.pin.word:"")),mk("span","Wings ≤ "+poem.wings));sheet.append(footer);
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
