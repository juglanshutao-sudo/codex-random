(() => {
  const G=Stride,$=id=>document.getElementById(id),KEY="borrowed-stride.v1";
  const sides=["朱方","蓝方"], sign=["▲","▼"], pad=n=>String(n).padStart(2,"0");
  let match={map:0,mode:"solo",choices:[]},selected=0,timer,reviewAt=0,reviewOther=false,saved="本机自动存档";
  function read(v){
    if(!v||!Number.isInteger(v.map)||!G.maps[v.map]||!["solo","duo"].includes(v.mode)||
       !Array.isArray(v.choices)||v.choices.length>12)throw Error("棋谱格式有误");
    G.replay(G.maps[v.map],v.choices);
    return {map:v.map,mode:v.mode,choices:[...v.choices]};
  }
  try{const raw=localStorage.getItem(KEY);if(raw)match=read(JSON.parse(raw));}
  catch{saved="存档无法读取 · 已开新局";}
  function save(){
    try{localStorage.setItem(KEY,JSON.stringify(match));saved="已保存到本机";}
    catch{saved="本局仅存于此窗口";}
  }
  const map=()=>G.maps[match.map],game=()=>G.replay(map(),match.choices),sname=i=>sides[i];
  function summary(r){return G.coord(r.from)+" → "+G.coord(r.to)+(r.blocked?" · 受阻":"");}
  function arrow(id,who){
    const c=G.cards[id],z=who?-1:1;
    const angle=Math.atan2(c.dx*z,-c.dy*z)*180/Math.PI;
    return '<svg aria-hidden="true" viewBox="0 0 48 48"><g transform="rotate('+angle+' 24 24)" stroke="currentColor" stroke-width="4.5" stroke-linecap="square" fill="none"><path d="M24 37V11m-10 9 10-10 10 10"/>'+(c.n===2?'<path d="M14 29l10-9 10 9"/>':'')+'</g></svg>';
  }
  function markers(m,s){
    return s.pos.map((p,i)=>'<div class="score '+(i?'blue':'red')+'"><span class="token">'+sign[i]+'</span><span><b>'+sname(i)+'</b><small>'+G.coord(p)+' → '+G.coord(m.goals[i])+' 站</small></span><span class="dist">'+m.dist[i][p]+'<small>格</small></span></div>').join("");
  }
  function receiptRow(type,i,name,r){
    return '<div class="receiptrow"><span class="actiontype">'+type+'</span><strong class="'+(i?'blue':'red')+'">'+sign[i]+' '+name+'</strong><span class="position">'+(r?summary(r):'本局结束')+'</span></div>';
  }
  function verdict(winner){
    return winner<0?"平局":sname(winner)+"胜出";
  }
  function previewHint(result){
    const {end}=result.state;
    if(!end)return "自走一张，余票由对方先走。";
    if(end.why==="自走进站")return "自走进站，"+verdict(end.winner)+"。余票不借出。";
    if(end.why==="借步进站")return "余票使对方借步进站，"+verdict(end.winner)+"。";
    return "自走后末班钟响，余票到期。按街距结算："+verdict(end.winner)+"。";
  }
  function draw(){
    clearTimeout(timer);
    const m=map(),{state:s}=game(),a=s.turn%2,b=1-a,ai=!s.end&&match.mode==="solo"&&a===1;
    if(ai)selected=G.computer(m,s);
    const res=s.end?null:G.play(m,s,selected),rec=res?.receipt;
    $("mapIndex").textContent="街区 "+pad(match.map+1)+"  /  "+m.en;
    $("mapName").textContent=m.name;
    $("modeLabel").textContent=match.mode==="solo"?"单人 · 对弈电脑":"双人 · 同屏对弈";
    $("phase").textContent=s.end?"终局回执":(ai?"电脑回合":sname(a)+"回合");
    $("turn").innerHTML='<b>'+pad(s.end?s.turn:s.turn+1)+'</b> / 12';
    $("deskTitle").textContent=s.end?(s.end.winner<0?"两方平局":sname(s.end.winner)+"胜出"):(!rec.forced?"选票定终局":"选一张，借一张");
    $("board").innerHTML=StreetBoard.render(m,s,rec,sname(0)+G.coord(s.pos[0])+"，"+sname(1)+G.coord(s.pos[1])+(rec?"。自走"+summary(rec.own)+"，借步"+(rec.forced?summary(rec.forced):"结束"):""));
    $("scores").innerHTML=markers(m,s);
    $("save").textContent=saved;
    $("undo").disabled=!match.choices.length;
    $("review").disabled=!match.choices.length;
    if(s.end){
      $("playpanel").innerHTML='<div class="endcard"><div class="end-icon">'+(s.end.winner<0?'＝':sign[s.end.winner])+'</div><h3>'+s.end.why+'</h3><p>'+(s.end.why==="末班钟响"?'距各自车站的最短街距为 '+m.dist[0][s.pos[0]]+' 比 '+m.dist[1][s.pos[1]]+' 格。':sname(s.end.winner)+'抵达 '+G.coord(m.goals[s.end.winner])+' 站。')+'</p></div><button id="viewEnd" class="go">复盘本局 <b>→</b></button><button id="again" class="wide">再来一局</button>';
      $("viewEnd").onclick=openReview;$("again").onclick=openSetup;return;
    }
    const pair=m.deck[s.turn];
    let cards="";
    for(let i=0;i<2;i++){
      const id=pair[i],c=G.cards[id],active=i===selected;
      cards+='<button id="card'+i+'" class="ticket '+(active?'chosen':'')+'" aria-pressed="'+active+'" '+(ai?'disabled':'')+'><span class="ticket-top"><b>'+pad(i+1)+'</b><i>'+(active?'●':'○')+'</i></span><span class="ticket-arrow">'+arrow(id,a)+'</span><strong>'+c.name+'</strong><small>'+c.desc+'</small><span class="stub">'+(active?'自走票':rec.forced?'借给对方':'本手不借出')+'</span></button>';
    }
    $("playpanel").innerHTML='<p class="hint">'+((ai?'电脑准备出发。':'')+previewHint(res))+'</p><div class="tickets">'+cards+'</div><div class="consequence"><div class="receipt-head">落点预览 <span>ROUTE PREVIEW</span></div>'+
      receiptRow("自走",a,G.cards[rec.card].name,rec.own)+receiptRow("借步",b,G.cards[rec.other].name,rec.forced)+'</div><button id="commit" class="go" '+(ai?'disabled':'')+'>'+(ai?'电脑准备出发':'确认出发')+' <b>→</b></button>'+
      '<div class="previous">'+(s.received?'上手借入'+G.cards[s.received.card].name+'，'+sname(a)+'已走 '+summary(s.received)+'。':'首手从 '+G.coord(s.pos[a])+' 出发，向 '+G.coord(m.goals[a])+' 站前进。')+'</div>';
    [0,1].forEach(i=>$("card"+i).onclick=()=>choose(i));
    $("commit").onclick=()=>commit(selected);
    if(ai&&!$("dialog").open)timer=setTimeout(()=>commit(selected),1200);
  }
  function choose(k){selected=k;draw();$("card"+k)?.focus({preventScroll:true});}
  function commit(k){
    const {state}=game();if(state.end||$("dialog").open)return;
    match.choices.push(k);selected=0;save();draw();
  }
  function modal(title,body){
    clearTimeout(timer);$("dialogTitle").textContent=title;$("dialogBody").innerHTML=body;
    if(!$("dialog").open)$("dialog").showModal();
  }
  function openSetup(){
    modal("更换棋局",'<form id="config"><fieldset><legend>街区</legend>'+G.maps.map((m,i)=>'<label><input type="radio" name="map" value="'+i+'" '+(i===match.map?'checked':'')+'> <b>'+pad(i+1)+'　'+m.name+'</b> <small>'+m.en+'</small></label>').join("")+'</fieldset><fieldset><legend>对弈方式</legend>'+[["solo","单人挑战电脑"],["duo","双人同屏对弈"]].map(([v,n])=>'<label><input type="radio" name="mode" value="'+v+'" '+(match.mode===v?'checked':'')+'> '+n+'</label>').join("")+'</fieldset><button class="go">开始新局 <b>→</b></button>'+(match.choices.length?'<p>开始后会替换本机保存的当前棋局。</p>':'')+'</form>');
    $("config").onsubmit=e=>{e.preventDefault();const form=new FormData(e.target);match={map:Number(form.get("map")),mode:form.get("mode"),choices:[]};selected=0;save();$("dialog").close();draw();};
  }
  function openReview(){reviewAt=Math.max(0,match.choices.length-1);reviewOther=false;showReview();}
  function showReview(){
    const m=map(),pre=G.replay(m,match.choices.slice(0,reviewAt)).state;
    const played=match.choices[reviewAt], branches=[played,1-played].map(k=>G.play(m,pre,k));
    const branchCards=branches.map(({state,receipt:e},i)=>{
      const reason=state.end?.why;
      const value=G.value(m,state,m.deck.length-state.turn);
      const outlook=verdict(value===0?-1:value>0?0:1);
      const forced=e.forced?G.cards[e.other].name+" "+summary(e.forced):reason==="末班钟响"?"余票到期":"进站，免借";
      const result=reason?reason+" · "+verdict(state.end.winner):"最优续局 · "+outlook;
      return '<button class="branch" id="branch-'+(i?'other':'actual')+'" aria-pressed="'+(Boolean(i)===reviewOther)+'"><small>'+(i?'如果改选':'实选')+'</small><b>'+G.cards[e.card].name+'</b><span>自走　'+summary(e.own)+'</span><span>借步　'+forced+'</span><strong>'+result+'</strong></button>';
    }).join("");
    const chosen=branches[Number(reviewOther)].receipt, label=reviewOther?'如果改选':'实际选票';
    const caption=label+'：自走 '+summary(chosen.own)+'，借步 '+(chosen.forced?summary(chosen.forced):'未执行');
    modal("逐手复盘",'<div class="reviewnav"><button id="prev" '+(!reviewAt?'disabled':'')+'>← 上一手</button><b>'+pad(reviewAt+1)+' / '+pad(match.choices.length)+'</b><button id="next" '+(reviewAt===match.choices.length-1?'disabled':'')+'>下一手 →</button></div><div class="mini-map">'+StreetBoard.render(m,pre,chosen,caption)+'</div><div class="review-caption">'+sname(chosen.a)+'自走 · '+label+'「'+G.cards[chosen.card].name+'」</div><div class="branches" aria-label="切换地图预演">'+branchCards+'</div><p>点票切换地图。实线是自走，虚线是对方的强制步。「最优续局」假设双方从这手起都选最有利的票。</p>');
    function navigate(delta){
      reviewAt+=delta;reviewOther=false;showReview();
      const button=$(delta<0?"prev":"next"), other=$(delta<0?"next":"prev");
      (button.disabled?other:button).focus();
    }
    $("prev").onclick=()=>navigate(-1);
    $("next").onclick=()=>navigate(1);
    [false,true].forEach(other=>{
      const id=other?"branch-other":"branch-actual";
      $(id).onclick=()=>{reviewOther=other;showReview();$(id).focus({preventScroll:true});};
    });
  }
  $("rules").onclick=()=>modal("行棋规则",'<ol class="rules"><li><b>抵达同色旗站即胜。</b>朱方朝北，蓝方朝南。票上的前后左右按持票者朝向解释。两人可以同格。</li><li><b>选一张自走，余票借出。</b>点票比较两条路线，再确认。对方先按借票走，若进站，立即结束；否则再挑自己的票。</li><li><b>街楼与边界会拦路。</b>整张票原地停步。疾行查两格，斜行只查斜向落点。经过旗站须在站上停下才算抵达。</li><li><b>第 12 手响末班钟。</b>最后一张自走后结算，不再借步。沿上下左右绕开街楼，距本站较近者胜，等距平局。</li></ol><h3>本街区牌序</h3><div class="queue">'+map().deck.map((p,i)=>'<span>'+pad(i+1)+'　'+G.cards[p[0]].name+' / '+G.cards[p[1]].name+'</span>').join("")+'</div><p>键盘 1、2 预览，空格确认。Tab 可依次操作所有按钮。</p>');
  $("undo").onclick=()=>{
    clearTimeout(timer);
    if(match.mode==="solo"){match.choices.pop();if(match.choices.length%2===1)match.choices.pop();}
    else match.choices.pop();
    selected=0;save();draw();
  };
  $("setup").onclick=openSetup;$("review").onclick=openReview;
  $("close").onclick=()=>$("dialog").close();$("dialog").addEventListener("close",draw);
  document.addEventListener("keydown",e=>{
    if(e.repeat||e.altKey||e.ctrlKey||e.metaKey||$("dialog").open)return;
    const s=game().state;if(s.end||(match.mode==="solo"&&s.turn%2))return;
    if(e.key==="1"||e.key==="2"){e.preventDefault();choose(Number(e.key)-1);}
    else if(e.code==="Space"&&(document.activeElement===document.body||document.activeElement.closest(".ticket,#commit"))){e.preventDefault();commit(selected);}
  });
  draw();
})();
