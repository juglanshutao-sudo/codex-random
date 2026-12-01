(function () {
'use strict';
const $=id=>document.getElementById(id);
const routes=Routes.levels();
const challenges=Routes.challengeLevels(TideDeck);
const allRoutes=[...routes,...challenges];
const byId=id=>allRoutes.find(level=>level.id===id);
const key='dengdu.v1';
const base=()=>({version:1,current:'reed',trips:{},best:{}});
let book=base(), picked=0, viewing=null, hintDepth=0, storageOK=true, sceneKey='';
function validTrip(level,moves) { return Boolean(level && Ferry.replay(level,moves)); }
function restore() {
  try {
    const raw=localStorage.getItem(key);if(!raw)return;
    const obj=JSON.parse(raw);
    if(obj.version!==1 || !byId(obj.current)) throw new Error();
    book.current=obj.current;
    for(const l of allRoutes) {
      if(validTrip(l,obj.trips?.[l.id]))book.trips[l.id]=obj.trips[l.id];
      const best=obj.best?.[l.id];
      if(validTrip(l,best)&&Ferry.replay(l,best).at(-1).across===(1<<l.people.length)-1)book.best[l.id]=best;
    }
  } catch { $('saveNote').textContent='未能读取本机进度。可读入之前导出的航谱。'; }
}
function save() {
  try {localStorage.setItem(key,JSON.stringify(book));storageOK=true;}
  catch {storageOK=false;}
  $('saveNote').textContent=storageOK?'进度已存于此浏览器。':'浏览器未能保存，离开前请导出航谱。';
}
const level=()=>byId(book.current);
const moves=()=>book.trips[book.current] || [];
const frames=()=>Ferry.replay(level(),moves());
const state=()=>frames()[viewing===null?moves().length:viewing];
const bankName=b=>b?'东岸':'西岸';
const full=l=>(1<<l.people.length)-1;
const sumWeight=(l,load)=>l.people.reduce((a,p,i)=>a+((load>>i)&1)*p.weight,0);
const pax=(l,load)=>l.people.filter((p,i)=>load & (1<<i)).map(p=>p.name).join('、');
function clearSelection(){picked=0;hintDepth=0;$('hintText').hidden=true;}
function changeRoute(id){book.current=id;viewing=null;clearSelection();save();render();}
function applyMove(load) {
  if(viewing!==null)return;
  const l=level(),next=Ferry.step(l,state(),load);if(!next)return;
  const path=[...moves(),load];book.trips[l.id]=path;
  if(next.across===full(l)&&(!book.best[l.id]||book.best[l.id].length>path.length))book.best[l.id]=[...path];
  clearSelection();save();render();
}
function preview() {
  const l=level(),s=state(), result=Ferry.inspect(l,s,picked);
  const done=s.across===full(l)||s.bell>=l.deadline;
  $('sail').disabled=Boolean(!picked||result.error||done||viewing!==null);
  $('wait').disabled=Boolean(!Ferry.step(l,s,0)||done||viewing!==null);
  $('undo').disabled=viewing!==null||!moves().length;
  $('sail').textContent=s.boat?'开船返西岸':'开船去东岸';
  $('forecast').className='';
  if(viewing!==null){$('forecast').textContent='复盘中 · 正在查看第 '+viewing+' 响的局面。';return;}
  if(s.across===full(l)){
    const shortest=l.shortest??Ferry.solve(l).length;
    const nextRoute=l.card?challenges.find(r=>r.tier===l.tier&&r.card===l.card+1):routes[routes.indexOf(l)+1];
    $('forecast').innerHTML='<div class="win"><strong>全员抵岸</strong>　用时 '+s.bell+' 响 · 最短 '+shortest+' 响'+(nextRoute?' <button class="textBtn" id="goNext">下一航线 →</button>':'　全卷终')+'</div>';
    if($('goNext'))$('goNext').onclick=()=>changeRoute(nextRoute.id);return;
  }
  if(s.bell>=l.deadline){$('forecast').textContent='天亮封渡，仍有旅客留在西岸。可撤回或从头试渡。';$('forecast').className='problem';return;}
  if(!picked){$('forecast').textContent='点选旅客预看安全余量，或候潮一响。';return;}
  if(result.error){$('forecast').textContent='载重 '+sumWeight(l,picked)+' / '+l.tides[s.bell%l.tides.length]+'　'+result.error;$('forecast').className='problem';return;}
  const margins=[0,1].map(b=>{const v=Ferry.light(l,result.next,b);return bankName(b)+'余 '+(v.available-v.needed)+' 光';});
  $('forecast').textContent='载重 '+sumWeight(l,picked)+' / '+l.tides[s.bell%l.tides.length]+'　到岸后 '+margins.join(' · ');
}
function renderBanks(l,s) {
  const active=document.activeElement?.dataset?.person;
  $('banks').replaceChildren();
  for(const b of [0,1]){
    const group=document.createElement('div');group.className='bank';
    const light=Ferry.light(l,s,b),count=l.people.filter((p,i)=>((s.across>>i)&1)===b).length;
    group.innerHTML='<div class="bankHead"><strong>'+bankName(b)+'</strong>'+(s.boat===b?'<em>船在此</em>':'')+'<span class="bankLight">'+count+' 人 · 有光 '+light.available+' / 需光 '+light.needed+'</span></div>';
    if(!count)group.innerHTML+='<div class="slot">此岸无人</div>';
    const row=document.createElement('div');row.className='people';
    for(const [i,p] of l.people.entries()){
      if(((s.across>>i)&1)!==b)continue;
      const btn=document.createElement('button');btn.className='trav';btn.type='button';btn.dataset.person=i;
      const lit=p.light>0&&p.until>s.bell?p.light:0;
      btn.disabled=viewing!==null||b!==s.boat||s.across===full(l)||s.bell>=l.deadline;
      btn.setAttribute('aria-pressed',Boolean(picked & (1<<i)));
      btn.style.setProperty('--tone',p.color);
      const lifetime=!p.light?'无灯':p.until<=s.bell?'已熄灯':p.until>l.deadline?'全程亮灯':'第 '+p.until+' 响熄灯';
      btn.innerHTML='<span class="seal" aria-hidden="true">'+p.role[0]+'</span><span class="travName">'+p.name+'</span><span class="role">'+p.role+'</span><span class="check" aria-hidden="true">✓</span><span class="travDetail">重 '+p.weight+' · 需 '+p.need+' · 光 '+lit+'<br>'+lifetime+'</span>';
      btn.onclick=()=>{picked^=1<<i;renderBanks(l,s);preview();};row.append(btn);
    }
    if(count)group.append(row);$('banks').append(group);
  }
  if(active!==undefined)$('banks').querySelector('[data-person="'+active+'"]')?.focus({preventScroll:true});
}
function render() {
  const l=level(),s=state(), finished=s.across===full(l);
  $('chapter').textContent=(l.card?'潮签 '+String(l.card).padStart(2,'0'):'航线 '+String(l.chapter).padStart(2,'0'))+'　/　'+l.stage;
  $('title').textContent=l.title;
  $('mission').textContent='天亮前，把 '+l.people.length+' 位旅客全部送到东岸。';
  $('ship').textContent='渡船停靠'+bankName(s.boat);
  $('passage').textContent='已抵岸 '+l.people.filter((_,i)=>(s.across>>i)&1).length+' / '+l.people.length+' 人';
  $('pickhelp').textContent='船灯 '+l.boatLamp+' 光 · 两岸核算';
  $('clock').textContent='已过 '+s.bell+' / '+l.deadline+' 响';
  $('lessonHead').textContent=l.stage+'要领';$('lesson').textContent=l.lesson;
  $('hint').disabled=viewing!==null||finished||s.bell>=l.deadline;
  const sceneState=s.boat+'/'+s.bell;
  if(sceneKey!==sceneState){drawRiver(s.boat,s.bell);sceneKey=sceneState;}
  renderBanks(l,s);
  $('tides').replaceChildren();
  for(let j=0;j<Math.min(6,l.deadline-s.bell);j++){
    const cell=document.createElement('div');cell.className='tide'+(j===0?' current':'');
    cell.innerHTML='<small>'+(j===0?'当前':'第 '+(s.bell+j+1)+' 班')+'</small><strong>'+l.tides[(s.bell+j)%l.tides.length]+'</strong><span class="tideWave" aria-hidden="true">∿</span>';$('tides').append(cell);
  }
  $('tideCycle').textContent='每 '+l.tides.length+' 响循环';
  $('log').replaceChildren();$('logEmpty').hidden=Boolean(moves().length);
  const timeline=frames();
  moves().forEach((load,i)=>{
    const li=document.createElement('li'),btn=document.createElement('button');
    btn.setAttribute('aria-current',viewing===i+1);
    btn.textContent=(i+1)+' · '+(load?(timeline[i].boat?'← ':'→ ')+pax(l,load):'候潮');
    btn.onclick=()=>{viewing=i+1;clearSelection();render();};li.append(btn);$('log').append(li);
  });
  $('replayTools').hidden=viewing===null;
  $('frame').textContent='第 '+(viewing??0)+' / '+moves().length+' 响';
  $('prev').disabled=viewing===0;$('next').disabled=viewing===moves().length;
  $('restart').disabled=!moves().length;
  $('exportBtn').disabled=!moves().length;
  preview();
}
function dialog(title) {
  $('panelTitle').textContent=title;$('panelBody').replaceChildren();$('panel').showModal();return $('panelBody');
}
$('routesBtn').onclick=()=>{
  const body=dialog('航线册');
  routes.forEach(l=>{
    const b=document.createElement('button');b.className='routeBtn'+(l.id===book.current?' active':'');
    b.innerHTML='<span class="routeName">'+String(l.chapter).padStart(2,'0')+'　'+l.title+'</span><small>'+l.people.length+' 人 · '+(book.best[l.id]?'纪录 '+book.best[l.id].length+' 响':l.stage)+'</small>';
    b.onclick=()=>{$('panel').close();changeRoute(l.id);};body.append(b);
  });
  const grid=document.createElement('section');grid.className='atlas';
  grid.innerHTML='<h3>潮签</h3><p class="statusHint">三档各十二签，同签的潮表与旅客固定。选一签即可开航。</p>';
  Routes.tierNames.forEach((tier,i)=>{
    const line=document.createElement('div');line.className='atlasRow';
    const label=document.createElement('strong');label.textContent=tier;line.append(label);
    const series=challenges.filter(l=>l.tier===i);
    series.forEach(l=>{
      const b=document.createElement('button');b.textContent=String(l.card).padStart(2,'0');
      b.setAttribute('aria-label',l.title+(book.best[l.id]?'，纪录 '+book.best[l.id].length+' 响':''));
      b.title=b.getAttribute('aria-label');if(book.best[l.id])b.className='cleared';
      if(l.id===book.current)b.setAttribute('aria-current','true');
      b.onclick=()=>{$('panel').close();changeRoute(l.id);};line.append(b);
    });grid.append(line);
  });body.append(grid);
};
$('rulesBtn').onclick=()=>{
  const d=dialog('渡船手册');
  d.innerHTML='<ol><li>把全体旅客送到东岸。每次开船或候潮都消耗一响；最后一响抵岸仍算成功。</li><li>点船所在岸的一位或多位旅客。总重量须在当前潮汐载重以内。船不能空驶，返程也须载人。</li><li>到岸或等待结束时，两岸各自需要足够的光。旅客的「需」相加就是需求；「光」来自未熄旅灯，船所在岸另加船灯。</li><li>写有「第 3 响熄灯」的旅灯在第 3 响结算时已灭。潮汐载重在出发前看，照明在走完该响后看。</li><li>航行记录可逐响复盘。撤回可改走别路，导出航谱可跨浏览器恢复。每条航线分别自动保存。</li></ol>';
};
$('closePanel').onclick=()=>$('panel').close();
$('sail').onclick=()=>applyMove(picked);$('wait').onclick=()=>applyMove(0);
$('undo').onclick=()=>{if(viewing===null&&moves().length){book.trips[book.current]=moves().slice(0,-1);clearSelection();save();render();}};
$('restart').onclick=()=>{
  const d=dialog('重新试渡？');d.innerHTML='<p class="statusHint">清空本次航行路线，保留此航线的通关纪录。</p><button class="confirm">重新开航</button>';
  d.querySelector('button').onclick=()=>{$('panel').close();book.trips[book.current]=[];viewing=null;clearSelection();save();render();};
};
$('prev').onclick=()=>{if(viewing>0){viewing--;render();}};$('next').onclick=()=>{if(viewing<moves().length){viewing++;render();}};
$('resume').onclick=()=>{viewing=null;render();};
$('hint').onclick=()=>{
  const l=level(),s=state(),path=Ferry.solve(l,s);hintDepth++;
  let message;
  if(!path)message='从这里已经无法按时抵达。撤回一响再看，必要时连续撤回。';
  else if(hintDepth===1){message=path[0]===0?'眼前的浅水未必适合开航。对照下一班的载重。':'先考虑'+(s.boat?'回程':'去程')+'后留在原岸的人，他们会失去船灯。';}
  else if(hintDepth===2)message=path[0]===0?'这一步应让船留在原岸。':'有一条最短续航路线，本班载 '+l.people.filter((_,i)=>path[0]&(1<<i)).length+' 人、共重 '+sumWeight(l,path[0])+'。';
  else message=path[0]===0?'下一步候潮一响。':'下一步带上'+pax(l,path[0])+'，开船去'+bankName(1-s.boat)+'。';
  $('hintText').textContent=message;$('hintText').hidden=false;
};
$('exportBtn').onclick=()=>{
  const blob=new Blob([JSON.stringify({format:'dengdu-replay',version:1,route:book.current,moves:moves()},null,2)],{type:'application/json'});
  const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='灯渡-'+book.current+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
};
$('importBtn').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files[0];$('file').value='';if(!file)return;
  try{
    if(file.size>16384)throw new Error();
    const obj=JSON.parse(await file.text()),l=byId(obj.route);
    if(obj.format!=='dengdu-replay'||obj.version!==1||!validTrip(l,obj.moves))throw new Error();
    const d=dialog('载入这份航谱？');d.innerHTML='<p class="statusHint">'+l.title+' · '+obj.moves.length+' 响。将替换这条航线的当前进度。</p><button class="confirm">载入航谱</button>';
    d.querySelector('button').onclick=()=>{book.trips[l.id]=obj.moves;const s=Ferry.replay(l,obj.moves).at(-1);if(s.across===full(l)&&(!book.best[l.id]||book.best[l.id].length>s.bell))book.best[l.id]=[...obj.moves];$('panel').close();changeRoute(l.id);};
  }catch{$('saveNote').textContent='读入失败：航谱格式、关卡或航次无效。当前进度已保留。';}
};
restore();render();
})();
