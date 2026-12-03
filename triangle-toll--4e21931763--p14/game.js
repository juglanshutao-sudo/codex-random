(() => {
  "use strict";
  const G=Toll, $=id=>document.getElementById(id);
  const names=["朱红","金黄","靛蓝"], marks=["●","▲","■"], fills=["#f0a18b","#efd080","#a6bfd4"];
  const storageKey="triangle-toll.match.v1";
  const token=c=>'<i aria-hidden="true" class="swatch c'+c+'">'+marks[c]+'</i>';
  let state=G.setup(5), mode="local", draft=null, replay=null, timer, epoch=0;
  const player=p=>"玩家 "+(p?"B":"A");
  const label=k=>state.g.points[k].label;
  function say(message) { $("notice").textContent=message; }
  function remember() {
    try { localStorage.setItem(storageKey,JSON.stringify({game:G.record(state,mode),draft})); }
    catch { say("浏览器存储不可用，可导出棋谱留存。"); }
  }
  function validDraft(d) {
    return d && Number.isInteger(d.k) && state.board[d.k]===-1 &&
      ((d.stage==="offer" || d.stage==="seal" && state.seals[state.moves.length%2]) ||
      (d.stage==="answer" && Array.isArray(d.offer) && d.offer.length===2 && G.pairs.some(pair=>pair.every(c=>d.offer.includes(c)))));
  }
  try {
    const saved=JSON.parse(localStorage.getItem(storageKey));
    if(saved) {state=G.load(saved.game);mode=saved.game.mode;draft=validDraft(saved.draft)?saved.draft:null;}
  } catch { say("本地存档未能读取，已打开新局。"); }
  function isCPU() {
    if(mode!=="cpu"||replay!==null||state.moves.length===state.g.inner.length) return false;
    return draft?.stage==="answer"?state.moves.length%2===0:state.moves.length%2===1;
  }
  function move(k,color,offer,seal) {
    G.apply(state,{k,color,offer,seal});
    draft=null;remember();render();
  }
  function ask(k,offer) {
    draft={k,stage:"answer",offer:[...offer]};remember();render();
  }
  function cpu() {
    if(!isCPU()) return;
    const result=G.analyze(state);
    if(draft?.stage==="answer"){
      const {k,offer}=draft;
      const a=result.actions.find(a=>!a.seal && a.k===k && a.offer.every(c=>offer.includes(c)));
      const c=a.offer[a.replies.indexOf(Math.min(...a.replies))];
      move(k,c,offer,false);
    } else {
      const a=result.actions[0];
      if(a.seal) move(a.k,a.offer[0],a.offer,true);
      else ask(a.k,a.offer);
    }
  }
  function point(k){
    if(isCPU()||replay!==null||state.board[k]!==-1||draft?.stage==="answer") return;
    draft={k,stage:"offer"};remember();render();
    $("controls").querySelector("button")?.focus({preventScroll:true});
  }
  function btn(container,title,action,cls="",html=false) {
    const el=document.createElement("button");
    if(html) el.innerHTML=title;else el.textContent=title;
    el.className=cls;el.addEventListener("click",action);container.append(el);return el;
  }
  function board(x,live) {
    const {g}=x,W=432,H=374;
    const loc=g.points.map(p=>[260+(p.c-p.r/2)*W/g.n,24+p.r*H/g.n]);
    const pts=ids=>ids.map(i=>loc[i].join(",")).join(" ");
    const edges=new Set();
    let svg="";
    g.faces.forEach((f,i)=>{
      if(x.owner[i]>=0) {
        const cx=f.reduce((a,k)=>a+loc[k][0],0)/3,cy=f.reduce((a,k)=>a+loc[k][1],0)/3;
        svg+='<polygon class="scored'+(x.owner[i]?"B":"A")+'" points="'+pts(f)+'"/><text class="ownership" x="'+cx+'" y="'+(cy+4)+'">'+(x.owner[i]?"B":"A")+'</text>';
      }
      for(let j=0;j<3;j++){
        const a=f[j],b=f[(j+1)%3];edges.add([Math.min(a,b),Math.max(a,b)].join(":"));
      }
    });
    for(const edge of edges){
      const [a,b]=edge.split(":").map(Number);
      svg+='<path class="gridline" d="M'+loc[a].join(" ")+' L'+loc[b].join(" ")+'"/>';
    }
    svg+='<polygon class="rim" points="'+pts([0,g.points.length-g.n-1,g.points.length-1])+'"/>';
    const actionable=live && !isCPU() && draft?.stage!=="answer";
    const hit=Math.min(28,W/g.n*.47);
    g.points.forEach((p,k)=>{
      const [xx,yy]=loc[k], c=x.board[k], selected=live && draft?.k===k;
      const last=x.moves.at(-1)?.k===k;
      const tr='transform="translate('+xx+' '+yy+')"';
      if(c<0){
        const attr=actionable?'role="button" tabindex="0" aria-label="选择 '+p.label+'" data-k="'+k+'"':'role="img" aria-label="空点 '+p.label+'"';
        svg+='<g '+attr+' '+tr+' class="'+(actionable?"spot ":"")+(selected?"chosen":"")+'"><circle r="'+hit+'" fill="transparent"/><circle class="halo" r="10" fill="#234637" stroke="#d8cda1" stroke-dasharray="3 3"/><path class="plus" d="M-4 0H4 M0 -4V4"/><text class="coord" y="23">'+p.label+'</text></g>';
        return;
      }
      const inside=p.color<0;
      const mark=['<circle r="3.4"/>','<path d="m0 -4.1 4.2 7.4h-8.4z"/>','<rect x="-3.3" y="-3.3" width="6.6" height="6.6"/>'][c];
      svg+='<g '+tr+' role="img" aria-label="'+p.label+' '+names[c]+'">'+(last?'<circle class="last-ring" r="15" fill="none" stroke="#f6e8bd" stroke-width="1.5"/>':'')+'<circle class="stone" r="'+(inside?11:9.5)+'" fill="'+fills[c]+'" stroke="#153a31" stroke-width="2"/><g class="stone-mark" fill="#284335">'+mark+'</g>'+(inside?'<text class="coord" y="24">'+p.label+'</text>':'')+'</g>';
    });
    $("board").innerHTML=svg;
  }
  $("board").addEventListener("click",e=>{const t=e.target.closest("[data-k]");if(t) point(Number(t.dataset.k));});
  $("board").addEventListener("keydown",e=>{
    const t=e.target.closest("[data-k]");
    if(t && ["Enter"," "].includes(e.key)) {e.preventDefault();point(Number(t.dataset.k));}
  });
  function dialog(title,body){
    $("dtitle").textContent=title;$("dbody").replaceChildren();
    if(typeof body==="string") $("dbody").innerHTML=body;else body($("dbody"));
    if(!$("dialog").open) $("dialog").showModal();
  }
  $("close").onclick=()=>$("dialog").close();
  $("dialog").onclick=e=>{if(e.target===$("dialog") && (e.offsetX<0||e.offsetY<0||e.offsetX>e.target.offsetWidth||e.offsetY>e.target.offsetHeight)) e.target.close();};
  $("rules").onclick=()=>dialog("怎样收取通行税",'<div class="helpgraphic">'+[0,1,2].map(token).join("")+' <b>三色各一，每面 1 分</b></div><ol><li><b>选点。</b>提案方点棋盘内任一带加号的空点。边上的彩色点已经固定。</li><li><b>提两色。</b>点一组颜色，把决定权交给对方。答方从两色中选一个，棋子立即落下。</li><li><b>收分。</b>看落点旁边最小的三角形。三个角分别是朱红、金黄、靛蓝，就把 1 分记给本手提案方。一手可收多面。</li><li><b>换手。</b>答方成为下一手提案方。每人整局可用一次封印，亲自指定落色。</li></ol><p>内点填满即结算，总分高者胜。面中央的 A / B 表示归属。双人模式由两人同屏操作。</p>');
  $("new").onclick=()=>dialog("新开棋局",body=>{
    body.innerHTML='<label class="formrow">对局模式<select id="chooseMode"><option value="local">同屏双人</option><option value="cpu">对弈电脑（你执 A）</option></select></label><label class="formrow">每边段数<select id="chooseSize">'+[4,5,6,7].map(n=>'<option value="'+n+'">'+n+' 段 · '+((n-1)*(n-2)/2)+' 手</option>').join("")+'</select></label><p>开始后会替换当前棋局。可先导出棋谱。</p>';
    $("chooseMode").value=mode;$("chooseSize").value=state.g.n;
    btn(body,"开始棋局",()=>{mode=$("chooseMode").value;state=G.setup(Number($("chooseSize").value));draft=null;replay=null;$("dialog").close();say("");remember();render();},"start primary");
  });
  function advice(){
    const analysis=G.analyze(state),a=analysis.actions[0];
    if(!a) return;
    const desc=a.seal?"封印指定"+names[a.offer[0]]:"提 "+a.offer.map(c=>names[c]).join("、");
    const p=state.moves.length%2, result=state.scores[p]-state.scores[1-p]+a.score;
    const fmt=n=>n>0?"+"+n:String(n);
    dialog("求解提示",'<p class="analysis"><b>'+label(a.k)+' · '+desc+'</b></p><p>'+ (analysis.exact?'已搜索至终局。双方按最优行动，当前提案方的终局分差为 <b>'+fmt(result)+'</b>。':'已搜索后续 '+analysis.horizon+' 手。该窗口结束时，提案方预计分差为 <b>'+fmt(result)+'</b>。')+'</p><p>剩余 '+(state.g.inner.length-state.moves.length)+' 个空点。'+(analysis.exact?'此局面采用精确逆推。':'超过 6 个空点时，电脑采用两手有限搜索。')+'</p>');
  }
  function reviewTurn(n){
    const before=G.load(G.record(state,mode),n-1), played=state.moves[n-1];
    const {actions,horizon,exact}=G.analyze(before), p=(n-1)%2, k=played.k;
    const choices=actions.filter(a=>a.k===k).sort((a,b)=>Number(a.seal)-Number(b.seal) || a.offer.join().localeCompare(b.offer.join()));
    const matching=choices.find(a=>a.seal===played.seal && a.offer.every(c=>played.offer.includes(c)));
    const gap=before.scores[p]-before.scores[1-p], signed=v=>v>0?"+"+v:String(v);
    const offerName=a=>(a.seal?"封印 ":"提 ")+a.offer.map(c=>names[c]).join("、");
    dialog("第 "+n+" 手 · 策略复盘",body=>{
      body.innerHTML='<p><b>'+player(p)+' 在 '+label(k)+'</b>。实战'+offerName(played)+'，落下'+names[played.color]+'。下列分差均为该提案方得分减对方得分。</p><label class="formrow">比较提案<select id="branchOffer"></select></label><div id="branchReplies"></div><div id="branchTrace"></div>';
      const select=$("branchOffer");
      for(const [i,a] of choices.entries()){
        const opt=document.createElement("option");
        opt.value=i;opt.textContent=offerName(a)+(a===matching?" · 实战提案":"");select.append(opt);
      }
      select.value=choices.indexOf(matching);
      function showBranch(){
        const a=choices[Number(select.value)], replies=$("branchReplies");
        replies.replaceChildren();
        const caption=document.createElement("p");
        caption.textContent=exact?"精确搜索至终局。点落色查看一种最优续着。":"有限搜索 "+horizon+" 手。点落色查看这段变化。";
        replies.append(caption);
        function trace(color){
          const branch=G.variation(before,a,color,horizon), at=a.offer.indexOf(color);
          replies.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",String(Number(b.dataset.c)===color)));
          const title=(exact?"终局":"窗口结束")+" A "+branch.scores[0]+" / B "+branch.scores[1]+"，提案方分差 "+signed(gap+a.replies[at]);
          const ledger=branch.line.map((m,j)=>'<li><b>'+((n-1+j)%2?"B":"A")+' · '+label(m.k)+'</b>　'+offerName(m)+(m.seal?"":" → "+names[m.color])+'　+'+m.gain+' 分</li>').join("");
          $("branchTrace").innerHTML='<h3>'+title+'</h3><ol start="'+n+'">'+ledger+'</ol>';
        }
        a.offer.forEach((c,i)=>{
          const gain=G.gainFaces(before.g,before.board,k,c).length;
          const note=a===matching && c===played.color?" · 实战落色":"";
          const el=btn(replies,token(c)+names[c]+'　当手 +'+gain+'　'+(exact?"终局":"窗口")+' '+signed(gap+a.replies[i])+note,()=>trace(c),"branch-choice",true);
          el.dataset.c=c;
        });
        trace(a===matching?played.color:a.offer[a.replies.indexOf(Math.min(...a.replies))]);
      }
      select.onchange=showBranch;showBranch();
    });
  }
  function paper(x){
    const short=["红","黄","蓝"], n=x.moves.length, total=x.g.inner.length;
    $("paperTitle").textContent=x.g.n+" 段纸上棋谱 · 已落 "+n+" / "+total+" 手";
    $("paperPlayers").innerHTML=[0,1].map(p=>'<div><b>玩家 '+(p?"B":"A")+'</b>　签名 __________　'+(x.seals[p]?"□ 可用":"☒ 已用")+'封印<br>当前 '+x.scores[p]+' 分　　终局得分 ______</div>').join("");
    const rows=Array.from({length:total},(_,i)=>{
      const m=x.moves[i], cells=m?[label(m.k),(m.seal?"封":"")+m.offer.map(c=>short[c]).join(""),short[m.color],String(m.faces.length)]:["","","",""];
      return '<tr><th>'+String(i+1).padStart(2,"0")+' '+(i%2?"B":"A")+'</th>'+cells.map(v=>'<td>'+v+'</td>').join("")+'</tr>';
    });
    const split=Math.ceil(total/2);
    $("paperMoves").innerHTML=[rows.slice(0,split),rows.slice(split)].map(part=>'<table><thead><tr><th>手 / 方</th><th>点位</th><th>提案</th><th>落色</th><th>得分</th></tr></thead><tbody>'+part.join("")+'</tbody></table>').join("");
  }
  $("print").onclick=()=>window.print();
  function render(){
    clearTimeout(timer);const generation=++epoch;
    const live=replay===null,x=live?state:G.load(G.record(state,mode),replay);
    const n=x.moves.length,total=x.g.inner.length,p=n%2,done=n===total,waiting=isCPU();
    $("mode").textContent=live?(mode==="cpu"?"人机对弈":"同屏双人"):"棋谱回放";
    $("gridcap").textContent="N = 0"+x.g.n+"  /  "+total+" 手";
    board(x,live);paper(x);
    for(let i=0;i<2;i++) $("score"+i).innerHTML='<b>'+player(i)+(mode==="cpu"&&i===1?' · 电脑':'')+'</b><small>'+(x.seals[i]?'◇ 封印可用':'× 已用封印')+'</small><strong>'+String(x.scores[i]).padStart(2,"0")+'</strong>';
    const c=$("controls");c.replaceChildren();
    const turn=(tag,title,tip)=>{$("turnTag").textContent=tag;$("turnTitle").textContent=title;$("instruct").textContent=tip;};
    $("turnCount").textContent=(live?"落子 ":"回放 ")+String(n).padStart(2,"0")+" / "+String(total).padStart(2,"0");
    if(!live){
      const m=x.moves.at(-1);
      turn("棋谱回放",m?'第 '+n+' 手 · '+label(m.k):"起始棋盘",m?player(1-p)+(m.seal?' 用封印指定 ':' 提 '+m.offer.map(c=>names[c]).join('、')+'，对手选 ')+names[m.color]+'。新增 '+m.faces.length+' 面。':"从第 1 手开始查看每次提案、落色和计分。");
      btn(c,"← 上一手",()=>{replay--;render();}).disabled=n===0;
      btn(c,"下一手 →",()=>{replay++;render();}).disabled=n===state.moves.length;
      if(n>0) btn(c,"策略复盘",()=>reviewTurn(n),"textbtn");
      btn(c,"返回对局",()=>{replay=null;render();},"textbtn");
    } else if(done) {
      turn("终局结算",player(x.scores[0]>x.scores[1]?0:1)+" 获胜",x.scores[0]+" 比 "+x.scores[1]+"，本局共收取 "+(x.scores[0]+x.scores[1])+" 个三色面的通行税。");
      btn(c,"从头回放",()=>{replay=0;render();},"primary");btn(c,"再开一局",()=>$("new").click());
    } else if(waiting) {
      turn("电脑行动",draft?.stage==="answer"?"电脑正在定色":"电脑正在提案","电脑执 B，稍候轮到你。");
      timer=setTimeout(()=>{if(epoch===generation) cpu();},320);
    } else if(!draft){
      turn(player(p)+" 提案","选择一个空点","点击棋盘内带加号的交点，再向对手提出两种颜色。");
      btn(c,"求解提示",advice,"textbtn");btn(c,"查看玩法",()=>$("rules").click(),"textbtn");
    } else if(draft.stage==="answer"){
      turn(player(1-p)+" 定色",label(draft.k)+" · 选定一色",player(p)+" 提出两色。你选的颜色将落在此处，新增的三色面归 "+player(p)+"。");
      for(const color of draft.offer) btn(c,token(color)+names[color],()=>move(draft.k,color,draft.offer,false),"option",true);
    } else {
      const {k,stage}=draft;
      turn(player(p)+(stage==="seal"?" 封印":" 提案"),label(k)+(stage==="seal"?" · 指定落色":" · 提出两色"),stage==="seal"?"选定颜色立即落子，并消耗你本局唯一的封印。":"点选一组颜色后，交给对手定色。");
      if(stage==="seal"){
        for(const color of G.colors) btn(c,token(color)+names[color],()=>move(k,color,[color],true),"option",true);
        btn(c,"返回提案",()=>{draft={k,stage:"offer"};remember();render();},"textbtn");
      } else {
        for(const pair of G.pairs) btn(c,pair.map(i=>token(i)+names[i]).join(" "),()=>ask(k,pair),"option",true);
        if(state.seals[p]) btn(c,"◇ 改用封印",()=>{draft={k,stage:"seal"};remember();render();},"textbtn");
        btn(c,"重选位置",()=>{draft=null;remember();render();},"textbtn");
      }
    }
    const moves=x.moves.slice(-3).reverse();
    $("history").innerHTML=moves.length?moves.map((m,j)=>'<div class="logrow"><span>'+String(n-j).padStart(2,"0")+'</span><b>'+player((n-j-1)%2)+' · '+label(m.k)+' · '+(m.seal?"封印":"")+names[m.color]+'</b><span>+'+m.faces.length+' 分</span></div>').join(""):'<p class="empty">尚无落子。</p>';
    $("replay").disabled=!state.moves.length||!live;
  }
  $("replay").onclick=()=>{replay=0;render();};
  $("save").onclick=()=>{
    const blob=new Blob([JSON.stringify(G.record(state,mode),null,2)],{type:"application/json"});
    const anchor=document.createElement("a"), url=URL.createObjectURL(blob);
    anchor.href=url;anchor.download="triangle-toll-"+state.g.n+"-"+state.moves.length+".json";anchor.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
    say("已导出 "+state.moves.length+" 手已落子棋谱。");
  };
  $("open").onclick=()=>$("file").click();
  $("file").onchange=async e=>{
    const file=e.target.files[0];if(!file)return;
    try{
      if(file.size>50000) throw Error("文件过大");
      const data=JSON.parse(await file.text()), next=G.load(data);
      state=next;mode=data.mode;draft=null;replay=null;remember();render();say("已读入 "+next.moves.length+" 手棋谱。");
    }catch{say("读入失败，请选择有效的三角通行税 JSON 棋谱。当前棋局已保留。");}
    e.target.value="";
  };
  render();
})();
