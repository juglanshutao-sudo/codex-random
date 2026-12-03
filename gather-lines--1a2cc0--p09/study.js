"use strict";
(() => {
  const dialog=$("study");
  const board=$("studyBoard");
  let table=[], frame=0;
  function tag(row) {
    if(row.first.winner===0) return "和棋";
    if(row.first.winner!==null) return row.first.winner===states[idx].side?"即胜":"送胜";
    return row.threats.length?"留下胜着":"挡住一手";
  }
  function selectedRow() {return table[Number($("candidate").value)];}
  function selectedReply(row) {return row.replies[Number($("reply").value)];}
  function draw() {
    const row=selectedRow(), reply=selectedReply(row);
    const shown=frame===0?states[idx]:frame===1?row.first:reply.end;
    const action=frame===0?null:frame===1?row.move:reply.note;
    const [from,to]=action && action!=="pass"?action.split("-").map(parse):[-1,-1];
    const parts=[groups(shown.board,1).length,groups(shown.board,-1).length];
    const description=(frame===0?"原局":action==="pass"?"强制跳过":sign(-shown.side)+" "+action)
      +" · 玄青 "+parts[0]+" 队，朱砂 "+parts[1]+" 队";
    board.setAttribute("aria-label",description);
    board.replaceChildren();
    for (let y=7;y>=0;y--) for (let x=0;x<8;x++) {
      const id=x+y*8, cell=document.createElement("span"), stone=shown.board[id];
      cell.className="studyCell"+((x+y)%2?" pale":"")+(id===from?" departure":"")+(id===to?" arrival":"");
      if (stone) {const chip=document.createElement("i");chip.className="piece "+(stone===1?"black":"red");cell.append(chip);}
      if(x===0 || y===0) {
        const label=document.createElement("small");label.textContent=x===0&&y===0?"a1":x===0?y+1:"abcdefgh"[x];
        cell.append(label);
      }
      board.append(cell);
    }
    $("studyCaption").textContent=description+(shown.winner===null?"":" · "+(shown.winner===0?"和棋":sign(shown.winner)+"胜"));
    dialog.querySelectorAll("[data-frame]").forEach(btn=>{
      const f=Number(btn.dataset.frame);
      btn.disabled=f===2&&!reply;btn.setAttribute("aria-pressed",String(f===frame));
    });
  }
  function choose() {
    const row=selectedRow(), name=sign(row.first.side);
    $("reply").replaceChildren();
    const winning=new Set(row.threats.map(r=>r.note));
    row.replies.forEach((reply,i)=>{
      $("reply").add(new Option(reply.note+(winning.has(reply.note)?" · 胜着":""),i));
    });
    const example=row.threats[0];
    if(example) $("reply").value=row.replies.indexOf(example);
    $("replyLabel").hidden=!row.replies.length;
    $("verdict").textContent=row.first.winner!==null?row.first.reason:
      name+" 有 "+row.replies.length+" 种应手，其中 "+row.threats.length+" 着能立即获胜。";
    frame=1;draw();
  }
  function open() {
    clearTimeout(timer);
    const state=states[idx];
    table=Loa.replyTable(state,states.slice(0,idx+1).map(key));
    if (!table.length) {schedule();return;}
    const counts=new Map();
    $("candidate").replaceChildren();
    table.forEach((row,i)=>{
      const label=tag(row);counts.set(label,(counts.get(label)||0)+1);
      $("candidate").add(new Option(row.move+" · "+label,i));
    });
    $("studySummary").textContent=sign(state.side)+" "+table.length+" 种合法着　"+[...counts].map(([k,v])=>k+" "+v).join(" / ");
    choose(); dialog.showModal();
  }
  $("studyOpen").onclick=open;
  $("studyClose").onclick=()=>dialog.close();
  dialog.onclose=()=>{table=[];schedule();};
  $("candidate").onchange=choose;
  $("reply").onchange=()=>{frame=2;draw();};
  dialog.querySelectorAll("[data-frame]").forEach(button=>{
    button.onclick=()=>{frame=Number(button.dataset.frame);draw();};
  });
})();
