(() => {
  const $ = s => document.querySelector(s);
  const puzzleBook = LanternBook.map(p => ({...p,...InkLogic.layout(p.rows)}));
  const storageKey = "lantern-press.play.v1";
  const inkNames = ["留白","靛青","朱砂"];
  const numerals = ["一","二","三","四"];
  const boardEl = $("#board"), dialog=$("#sheet");
  let proofLine=0, proofPage=0;
  let active=0, records=[], tool=1, selected=0, stroke=null, pending=null, message="", displayedHint=null, storageOK=true;
  function newRecord(p) {
    const board=Array(p.size*p.size).fill(-1);
    p.printed.forEach(i => board[i]=Number(p.rows.join("")[i]));
    return {board,history:[],collected:false};
  }
  function validBoard(data,p) {
    return Array.isArray(data) && data.length===p.size*p.size && data.every(v => [-1,0,1,2].includes(v)) && p.printed.every(id=>data[id]===Number(p.rows.join("")[id]));
  }
  function loadSave() {
    const raw=localStorage.getItem(storageKey);
    let saved;
    try { saved=JSON.parse(raw) } catch { saved=null; }
    const entries=puzzleBook.map((p,i)=>{
      const item=saved?.records?.[i];
      if (!validBoard(item?.board,p)) return newRecord(p);
      return {board:item.board,history:Array.isArray(item.history)?item.history.filter(b=>validBoard(b,p)).slice(-120):[],collected:item.collected===true};
    });
    const index=saved?.active;
    return {
      active:Number.isInteger(index) && puzzleBook[index] && (index===0 || entries[index-1].collected)?index:0,
      tool:[0,1,2].includes(saved?.tool)?saved.tool:1,
      records:entries
    };
  }
  function read() {
    try { ({active,tool,records}=loadSave()); }
    catch { records=puzzleBook.map(newRecord); }
  }
  // Each action saves only the fields it owns; a background tab may have an older board.
  function save({ink=false,plate=false,index=null}={}) {
    try {
      const latest=loadSave();
      if(ink)latest.tool=tool;
      if(index!==null) {
        const local=records[index];
        latest.records[index]={...local,collected:local.collected || latest.records[index].collected};
      }
      if(plate)latest.active=active;
      localStorage.setItem(storageKey,JSON.stringify(latest));
      if(index!==null)records[index].collected=latest.records[index].collected;
      if(plate)records=latest.records;
      storageOK=true;
    } catch {storageOK=false}
    $("#save-state").innerHTML=storageOK?"<i></i>本机已存":"本次暂存";
  }
  const puzzle=()=>puzzleBook[active], rec=()=>records[active];
  function unlocked(i) { return i===0 || records[i-1].collected; }
  function finished(){return InkLogic.complete(puzzle().lines,rec().board)}
  function count(){return records.filter(r=>r.collected).length}
  function axis(line) {return "第"+(line.k+1)+(line.vertical?"列":"行")}
  function defaultMessage() {
    if (finished()) return '此版已点亮。 <button data-action="victory">查看灯画 →</button>';
    if (active===0) return "两格底墨已印好。数字表示连续墨格数，先找能填满的一行。";
    return "按顺序读线索。异色可以相接，同色两段之间至少留一格。";
  }
  function notes() {
    $("#message").innerHTML=message || defaultMessage();
  }
  function markTool(v) {
    tool=v;
    document.querySelectorAll("[data-tool]").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.tool===v)));
  }
  function fit() {
    const p=puzzle(), area=$(".board-area").clientWidth;
    const mobile=window.innerWidth<=650;
    const rowDepth=Math.max(...p.lines.filter(l=>!l.vertical).map(l=>l.clues.length));
    const colDepth=Math.max(...p.lines.filter(l=>l.vertical).map(l=>l.clues.length));
    const left=Math.max(39,rowDepth*(mobile?19:23)+8), top=colDepth*(mobile?20:23)+8;
    const cell=Math.min(Math.floor((area-left)/p.size),Math.round((mobile?236:264)/p.size)+1);
    boardEl.style.setProperty("--cell",cell+"px");
    boardEl.style.setProperty("--left",left+"px");boardEl.style.setProperty("--top",top+"px");
  }
  function build() {
    const p=puzzle();
    $("#plate-id").textContent="PLATE "+String(active+1).padStart(2,"0")+" / 04";
    $("#size").textContent=p.size+" × "+p.size;
    $("#level-name").textContent=p.name;
    $("#level-sub").textContent="第"+numerals[active]+"盏 · "+p.sub;
    boardEl.style.setProperty("--n",p.size);
    boardEl.replaceChildren();
    const key=document.createElement("span");key.className="board-key";key.innerHTML="列 ↓<br>行 →";boardEl.append(key);
    function heading(line) {
      const el=document.createElement("button");
      el.type="button"; el.tabIndex=-1; el.title="查看"+axis(line)+"的可行排法";
      el.className="clues "+(line.vertical?"col":"row");el.dataset.line=(line.vertical?p.size:0)+line.k;
      el.setAttribute("aria-label",axis(line)+"线索 "+line.clues.map(([v,n])=>inkNames[v]+n).join("、"));
      el.innerHTML=(line.clues.length?line.clues:[[0,0]]).map(([v,n])=>'<b class="clue ink'+v+'">'+n+'</b>').join("");
      boardEl.append(el);
    }
    p.lines.slice(p.size).forEach(heading);
    for (let r=0;r<p.size;r++) {
      heading(p.lines[r]);
      for (let c=0;c<p.size;c++) {
        const id=r*p.size+c, b=document.createElement("button");
        b.type="button";b.className=["cell",!r?"edge-top":"",!c?"edge-left":"",r===p.size-1?"edge-bottom":"",c===p.size-1?"edge-right":"",p.printed.includes(id)?"seed":""].filter(Boolean).join(" ");
        b.dataset.id=id;
        boardEl.append(b);
      }
    }
    fit(); refresh();
  }
  function refresh() {
    const p=puzzle(), values=rec().board;
    boardEl.querySelectorAll(".cell").forEach(b=>{
      const i=+b.dataset.id,r=Math.floor(i/p.size),c=i%p.size,v=values[i];
      b.dataset.v=v;b.tabIndex=i===selected?0:-1;
      b.classList.toggle("focused",i===selected);
      b.classList.toggle("hinted",displayedHint?.id===i);
      b.setAttribute("aria-label","第"+(r+1)+"行第"+(c+1)+"列，"+(v<0?"未定":inkNames[v])+(p.printed.includes(i)?"，预印底墨":""));
    });
    boardEl.querySelectorAll(".clues").forEach(b=>{
      const line=p.lines[+b.dataset.line], marks=line.ids.map(i=>values[i]);
      b.classList.toggle("done",JSON.stringify(InkLogic.runs(marks))===JSON.stringify(line.clues));
      b.classList.toggle("active",displayedHint?.line===line);
      b.classList.toggle("bad",displayedHint?.kind==="conflict"&&displayedHint.line===line);
    });
    $("#album-count").textContent=count()+"/4";$("#undo").disabled=!rec().history.length;
    $("#hint").disabled=finished();
    markTool(tool); notes();
  }
  function cleanHint() { pending=null; displayedHint=null; message=""; }
  function setActive(i,index=null) {
    active=i;selected=0;proofLine=0;proofPage=0;stroke=null;cleanHint();dialog.close();save({plate:true,index});build();
  }
  function setPosition(i,focus=false) {
    selected=i;
    boardEl.querySelectorAll(".cell.focused").forEach(b=>{b.classList.remove("focused");b.tabIndex=-1});
    const b=boardEl.querySelector('[data-id="'+i+'"]');
    b.classList.add("focused");b.tabIndex=0;if (focus) b.focus({preventScroll:true});
  }
  function put(id) {
    if (stroke.visited.has(id)) return;
    stroke.visited.add(id); if(puzzle().printed.includes(id))return;
    rec().board[id]=stroke.value;
    boardEl.querySelector('[data-id="'+id+'"]').dataset.v=stroke.value;
  }
  function begin(id,v) {
    setPosition(id);
    if (finished()) {message=defaultMessage();notes();return false}
    if (puzzle().printed.includes(id)) {message="这是预印底墨，可用它推断同一行或列。";notes();return false}
    cleanHint();stroke={before:rec().board.slice(),value:rec().board[id]===v?-1:v,visited:new Set(),last:id};put(id);return true;
  }
  function commit() {
    if (!stroke) return;
    const old=stroke.before;stroke=null;
    if (old.some((v,i)=>rec().board[i]!==v)) {
      rec().history.push(old);if(rec().history.length>120)rec().history.shift();
      const solved=finished();if(solved)rec().collected=true;
      save({index:active});refresh();if(solved)victory();
    } else refresh();
  }
  function undo() {
    commit();
    const before=rec().history.pop();if(!before)return;
    rec().board=before;cleanHint();message="已撤销上一笔。";save({index:active});refresh();
  }
  boardEl.addEventListener("pointerdown",e=>{
    const target=e.target.closest(".cell");if (!target||e.button>2||e.button===1||stroke)return;
    e.preventDefault();const id=+target.dataset.id;
    if(begin(id,e.button===2?0:tool)){stroke.pointer=e.pointerId;boardEl.setPointerCapture(e.pointerId);target.focus({preventScroll:true})}
  });
  boardEl.addEventListener("pointermove",e=>{
    if(!stroke || stroke.pointer!==e.pointerId)return;
    const cell=document.elementFromPoint(e.clientX,e.clientY)?.closest(".cell");if(!cell)return;
    const id=+cell.dataset.id,last=stroke.last,n=puzzle().size;
    if(Math.floor(id/n)===Math.floor(last/n) || id%n===last%n) {
      const step=(Math.abs(id-last)<n?1:n)*Math.sign(id-last);
      if(step) for(let i=last+step;i!==id;i+=step)put(i);
    }
    put(id);stroke.last=id;setPosition(id);
  });
  for(const event of ["pointerup","pointercancel","lostpointercapture"])
    boardEl.addEventListener(event,e=>{if(stroke?.pointer===e.pointerId)commit()});
  boardEl.addEventListener("contextmenu",e=>e.preventDefault());
  boardEl.addEventListener("click",e=>{
    const heading=e.target.closest(".clues");
    if(heading){openProof(+heading.dataset.line);return}
    if(e.detail===0 && e.target.matches(".cell") && begin(+e.target.dataset.id,tool))commit();
  });
  boardEl.addEventListener("keydown",e=>{
    if(!e.target.matches(".cell"))return;
    const n=puzzle().size,id=+e.target.dataset.id,c=id%n,r=Math.floor(id/n);
    const targets={ArrowUp:Math.max(0,r-1)*n+c,ArrowDown:Math.min(n-1,r+1)*n+c,ArrowLeft:r*n+Math.max(0,c-1),ArrowRight:r*n+Math.min(n-1,c+1),Home:r*n,End:r*n+n-1};
    if(Object.hasOwn(targets,e.key)){e.preventDefault();setPosition(targets[e.key],true)}
    else if([" ","Enter"].includes(e.key)){e.preventDefault();if(!e.repeat && begin(id,tool))commit()}
    else if(["Backspace","Delete"].includes(e.key)){e.preventDefault();if(rec().board[id]>=0 && begin(id,rec().board[id])) commit()}
  });
  document.addEventListener("keydown",e=>{
    if(dialog.open || e.altKey || e.isComposing)return;
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="z"&&!e.shiftKey){e.preventDefault();undo();return}
    if(e.ctrlKey||e.metaKey)return;
    if(["1","2","3"].includes(e.key)){markTool([1,2,0][+e.key-1]);save({ink:true})}
  });
  document.querySelectorAll("[data-tool]").forEach(b=>b.onclick=()=>{markTool(+b.dataset.tool);save({ink:true})});
  $("#undo").onclick=undo;
  function hint() {
    const p=puzzle(), h=InkLogic.explain(p.lines,rec().board);
    pending=null;displayedHint=h;
    if(h.kind==="forced") {
      pending=h;const i=h.id;
      message=axis(h.line)+"有 "+h.options.length+" 种可行排法，都要求第 "+(Math.floor(i/p.size)+1)+" 行第 "+(i%p.size+1)+" 列为"+inkNames[h.value]+'。 <button data-action="apply">落此笔</button>';
    } else if(h.kind==="conflict") {
      message=axis(h.line)+"没有符合当前标记的排法。请检查该线，或撤销最近一笔。";
    } else if(h.kind==="chain") {
      message="交叉推演后，"+axis(h.line)+"没有可行排法。请回查之前的标记。";
    } else message="当前无法从单行或单列推出新格，可尝试交叉检查。";
    refresh();
  }
  $("#hint").onclick=hint;
  function strip(values) {
    const names=values.map(v=>v<0?"未定":inkNames[v]).join("、");
    return '<span class="strip" role="img" aria-label="'+names+'">'+values.map(v=>'<i class="s'+v+'" aria-hidden="true">'+(v<0?"·":v===0?"×":"")+'</i>').join("")+'</span>';
  }
  function proofView() {
    const p=puzzle(), line=p.lines[proofLine], values=line.ids.map(i=>rec().board[i]);
    const options=InkLogic.inspect(line,rec().board);
    const pageSize=5, pageCount=Math.max(1,Math.ceil(options.length/pageSize));
    proofPage=Math.max(0,Math.min(pageCount-1,proofPage));
    const start=proofPage*pageSize, shown=options.slice(start,start+pageSize);
    const allAgree=values.map((_,i)=>options.length && options.every(o=>o[i]===options[0][i])?options[0][i]:-1);
    const sample=shown.map((option,i)=>'<div class="proof-row"><span>排法 '+(start+i+1)+'</span>'+strip(option)+'</div>').join("");
    const navigation='<div class="proof-nav"><button data-action="prev-proof" '+(!proofPage?"disabled":"")+'>上一页</button><span>'+(proofPage+1)+' / '+pageCount+'</span><button data-action="next-proof" '+(proofPage+1>=pageCount?"disabled":"")+'>下一页</button></div>';
    const controls='<label class="proof-select">检查线索 <select id="proof-select">'+p.lines.map((l,i)=>'<option value="'+i+'" '+(i===proofLine?"selected":"")+'>'+axis(l)+'</option>').join("")+'</select></label>';
    const direction=line.vertical?"从上到下":"从左到右";
    show('<small class="eyebrow">LINE PROOF</small><h2>排法对照</h2>'+controls+'<p>'+axis(line)+'的线索（'+direction+'）为 '+(line.clues.map(([v,n])=>inkNames[v]+n).join("、")||"空行")+'。当前标记筛出 <strong>'+options.length+'</strong> 种排法。</p><div class="proof-row current"><span>当前标记</span>'+strip(values)+'</div>'+(options.length?'<div class="proof-row common"><span>全体共识</span>'+strip(allAgree)+'</div><p class="proof-note">点号表示尚未确定，叉号表示留白。共识取全部排法的交集。</p><div class="proof-samples">'+sample+'</div>'+(pageCount>1?navigation:""):'<p class="proof-note">这一线的标记发生冲突。回到棋盘，擦除或撤销一笔后再看。</p>')+'<button class="primary" data-action="close">回到棋盘</button>');
    $("#proof-select").onchange=e=>{proofLine=+e.target.value;proofPage=0;proofView();$("#proof-select").focus()};
  }
  function openProof(lineIndex) {
    proofLine=lineIndex;proofPage=0;proofView();
  }
  $("#inspect").onclick=()=>openProof(displayedHint?.line?puzzle().lines.indexOf(displayedHint.line):Math.floor(selected/puzzle().size));
  function show(html) {
    $("#sheet-body").innerHTML=html;$("#sheet-body h2").id="sheet-title";if(!dialog.open)dialog.showModal();
    $("#close").focus({preventScroll:true});
  }
  function miniature(p) {
    return '<div class="mini" aria-label="'+p.name+'完版图" style="--n:'+p.size+'">'+p.rows.join("").split("").map(v=>'<i class="v'+v+'"></i>').join("")+'</div>';
  }
  function victory() {
    const p=puzzle(), all=count()===records.length;
    show('<small class="eyebrow">'+(all?"COMPLETE EDITION":"PRINT COMPLETE")+'</small><h2>'+(all?"四灯齐明":p.name+"已点亮")+'</h2><div class="folio-page">'+miniature(p)+'<p>'+p.verse+'</p></div><div class="dialog-actions">'+(active<3?'<button class="primary" data-go="'+(active+1)+'">下一盏 · '+puzzleBook[active+1].name+' →</button><button class="secondary" data-action="album">我的灯册</button>':'<button class="primary" data-action="album">展开四灯册 →</button>')+'</div>');
  }
  function album() {
    show('<small class="eyebrow">PRINT COLLECTION</small><h2>灯画册</h2><p>已收藏 '+count()+' / 4 幅。'+(count()===4?"四版已成册，点开可欣赏或重印。":"点亮上一盏，即可翻到下一版。")+'</p><div class="collection">'+puzzleBook.map((p,i)=>'<button data-go="'+i+'" '+(unlocked(i)?"":"disabled")+'><span class="album-preview">'+(records[i].collected?miniature(p):'<svg aria-hidden="true"><use href="#lamp-icon"/></svg>')+'</span><strong>'+numerals[i]+' · '+p.name+'</strong><small>'+(records[i].collected?"已收藏 · 查看":unlocked(i)?"已开版 · 继续":"待前版点亮")+'</small></button>').join("")+'</div>');
  }
  function help() {
    show('<small class="eyebrow">PRINTING GUIDE</small><h2>如何上墨</h2><p>读左侧每一行和上方每一列的数字。每个数字是一段连续墨格的长度，颜色和顺序都要吻合。</p><p><b>异色可相接</b>　靛 2、朱 1 可印成 <span class="bits"><i class="v1"></i><i class="v1"></i><i class="v2"></i></span>。</p><p><b>同色须分开</b>　朱 1、朱 1 至少隔一格 <span class="bits"><i class="v2"></i><i class="v0"></i><i class="v2"></i></span>。</p><p>点行列数字或“看排法”可对照当前全部可行排法。选墨后点格或拖动，一笔可撤销。再点同色可擦除，右键标留白。只需印齐彩格，空白标记可省略。有小圆点的格是预印底墨。</p><p>键盘：Tab 进入棋盘，方向键移动，1 / 2 / 3 选墨，空格或回车落笔，Delete 擦除，Ctrl / ⌘ + Z 撤销。</p><button class="primary" data-action="close">回到印台</button>');
  }
  function collectedPage(i) {
    const p=puzzleBook[i];
    const resume=InkLogic.complete(p.lines,records[i].board)?"":'<button class="primary" data-action="resume" data-index="'+i+'">继续重印</button>';
    show('<small class="eyebrow">PLATE 0'+(i+1)+' · '+p.roman+'</small><h2>'+p.name+'</h2><div class="folio-page">'+miniature(p)+'<p>'+p.verse+'</p></div><div class="dialog-actions">'+resume+'<button class="secondary" data-action="replay" data-index="'+i+'">重印这一版</button><button class="secondary" data-action="album">返回灯册</button></div>');
  }
  function confirmReplay(i) {
    show('<small class="eyebrow">REPRINT</small><h2>重印《'+puzzleBook[i].name+'》？</h2><p>本版棋盘和撤销记录会重新开始，收藏的灯画仍在册中。</p><div class="dialog-actions"><button class="primary" data-action="reset" data-index="'+i+'">开始重印</button><button class="secondary" data-action="album">返回灯册</button></div>');
  }
  document.addEventListener("click",e=>{
    const btn=e.target.closest("[data-action],[data-go]");if(!btn||btn.disabled)return;
    if(btn.hasAttribute("data-go")){
      const i=+btn.dataset.go;
      if(unlocked(i)){if(records[i].collected && btn.closest(".collection"))collectedPage(i);else setActive(i)}
      return;
    }
    switch(btn.dataset.action){
      case "close":dialog.close();break;
      case "prev-proof":case "next-proof":{
        proofPage+=btn.dataset.action==="next-proof"?1:-1;proofView();
        const next=$('[data-action="'+btn.dataset.action+'"]');
        if(next&&!next.disabled)next.focus();
        break;
      }
      case "victory":victory();break;
      case "album":album();break;
      case "resume":setActive(+btn.dataset.index);break;
      case "replay":confirmReplay(+btn.dataset.index);break;
      case "reset":{const i=+btn.dataset.index;const collected=records[i].collected;records[i]=newRecord(puzzleBook[i]);records[i].collected=collected;setActive(i,i);break}
      case "apply":{if(pending){const h=pending;if(begin(h.id,h.value))commit()}break}
    }
  });
  $("#album").onclick=album;$("#help").onclick=help;$("#close").onclick=()=>dialog.close();
  dialog.addEventListener("click",e=>{if(e.target===dialog)dialog.close()});
  window.addEventListener("resize",fit);
  read();build();save();
})();
