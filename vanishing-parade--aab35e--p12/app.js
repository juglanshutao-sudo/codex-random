"use strict";
(() => {
  const P=globalThis.Parade, S=globalThis.Plate, el=id=>document.getElementById(id);
  const state={edition:"quay",phase:0,mode:"show",reveal:false,origin:1};
  const edition=()=>P.editions[state.edition];
  function patch(){
    const l=el("left").value,r=el("right").value;
    return state.mode!=="puzzle"?edition().target:(l&&r?[Number(l),Number(r)]:null);
  }
  function resetDrawing(){el("left").value="";el("right").value="";el("judgment").textContent="";}
  function puzzle(){
    const E=edition(), pair=patch();
    // Each witness is cropped from the very same material used for printing.
    // Coordinate origin is at the center of the LOWER B registration station.
    let out='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 102" aria-label="两站帽檐接缝的放大校样">';
    for(let phase=0;phase<2;phase++){
      const marks=P.assemble(state.edition,phase,pair).filter(s=>s.dest===1);
      const dx=4+phase*160;
      out+='<svg x="'+dx+'" y="0" width="152" height="62" viewBox="81 -7 30 13"><rect x="81" y="-7" width="30" height="13" fill="#e0dfcd"/>';
      out+=marks.map(s=>P.mark(s)).join("")+'<path d="M81 0H111" fill="none" stroke="#904330" stroke-width=".15" stroke-dasharray=".6 .6"/>';
      out+='<path d="M96 3.3l.7 .7-.7 .7-.7-.7z" fill="#eab663"/></svg>';
      out+='<text x="'+(dx+1)+'" y="76" font-size="9" fill="#173c3b">'+(phase?"第二站 · 右侧线尾":"第一站 · 左侧线尾")+'</text>';
      for(const val of [-8,-4,4,8]){
        const x=dx+76+val*62/13;
        out+='<text x="'+x+'" y="91" text-anchor="middle" font-size="7" fill="#173c3b">'+val+'</text>';
      }
    }
    el("puzzleArt").innerHTML=out+'</svg>';
  }
  function proof(){
    const n=edition().modules.length+1;
    el("origin").innerHTML=Array.from({length:n},(_,i)=>'<option value="'+i+'">旅人 '+P.labels[i]+'</option>').join("");
    el("origin").value=String(state.origin);
    const ms=P.assemble(state.edition,state.phase).filter(s=>s.i===state.origin);
    const groups=["U","L"].map(side=>{
      const ss=ms.filter(s=>s.side===side), label=side==="U"?"上带":"下带";
      if(!ss.length)return label+"为空";
      return label+"的 "+ss.length+" 笔归入 "+P.labels[ss[0].dest]+" 位";
    });
    el("provenance").textContent="首站旅人 "+P.labels[state.origin]+"：当前"+groups.join("，")+"。";
    el("ledger").innerHTML=ms.map(s=>'<tr><td>'+s.id+'</td><td>'+s.name+'</td><td>'+P.length(s).toFixed(2)+'</td><td>'+P.labels[s.dest]+'</td></tr>').join("");
  }
  function render(animate=false){
    const E=edition(), n=E.modules.length+1, second=Boolean(state.phase),isProof=state.mode==="trace",isPuzzle=state.mode==="puzzle";
    el("editionName").textContent=E.title;
    el("stop").textContent=second?"第二站 / II":"第一站 / I";
    el("registration").textContent=second?"II 对 0 · 已左移 32 mm":"I 对 0 · 起点";
    el("shift").textContent=second?"→  移回第一站":"←  移至第二站";
    el("count").textContent=state.reveal?"收起人数":"核对人数";
    el("count").setAttribute("aria-expanded",String(state.reveal));
    el("total").textContent=state.reveal?P.occupants(state.edition,state.phase).filter(o=>o.kinds.length>0).length+" 位撑伞者":"";
    el("picture").innerHTML=S.svg(state.edition,state.phase,{proof:isProof,focus:state.origin,patch:patch()});
    el("picture").dataset.phase=String(state.phase);
    if(animate && !matchMedia("(prefers-reduced-motion: reduce)").matches){
      const band=el("picture").querySelector('[data-band="U"]');
      const motion=document.createElementNS("http://www.w3.org/2000/svg","animateTransform");
      for(const [k,v] of Object.entries({attributeName:"transform",type:"translate",from:(second?64:-64)+" 0",to:"0 0",dur:"0.52s",begin:"indefinite",fill:"remove"}))motion.setAttribute(k,v);
      band.append(motion);if(motion.beginElement)motion.beginElement();
    }
    el("trace").setAttribute("aria-pressed",String(isProof));el("solve").setAttribute("aria-pressed",String(isPuzzle));
    el("tracePanel").hidden=!isProof;el("puzzlePanel").hidden=!isPuzzle;
    if(isProof)proof();
    if(isPuzzle)puzzle();
    el("files").innerHTML=[["complete","演出纸带"],["blank","补骨纸带"],["proof","透明校样"]].map(([mode,label])=>'<a href="print/'+state.edition+'-'+mode+'.svg" target="_blank" rel="noopener">'+label+' ↗</a>').join("")+'<a href="evidence/'+state.edition+'-ledger.csv" download>逐笔账本 ↓</a>';
  }
  el("edition").addEventListener("change",e=>{
    state.edition=e.target.value;state.phase=0;state.origin=1;state.reveal=false;resetDrawing();render();
  });
  el("shift").onclick=()=>{state.phase=1-state.phase;state.reveal=false;render(true);};
  el("count").onclick=()=>{state.reveal=!state.reveal;render();};
  function mode(value,panel){
    state.mode=state.mode===value?"show":value;
    if(state.mode==="puzzle")resetDrawing();
    render();
    if(state.mode===value)el(panel).scrollIntoView({block:"nearest",behavior:"instant"});
  }
  el("trace").onclick=()=>mode("trace","tracePanel");el("solve").onclick=()=>mode("puzzle","puzzlePanel");
  el("origin").onchange=e=>{state.origin=Number(e.target.value);render();};
  for(const id of ["left","right"])el(id).onchange=()=>{el("judgment").textContent="";render();};
  el("check").onclick=()=>{
    const xy=patch();
    if(!xy){el("judgment").textContent="请先选好左端与右端。";return;}
    const [a,b]=P.joints(state.edition,...xy);
    el("judgment").textContent=a&&b?"两站均接通。金线已补回帽檐，可移动上带检查。":("第一站"+(a?"接通":"断开")+"，第二站"+(b?"接通":"断开")+"。请按线尾重画。");
  };
  render();
})();