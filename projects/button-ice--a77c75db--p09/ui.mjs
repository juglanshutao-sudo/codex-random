import {fresh,sideToPlay,matchOver,score,submit,nextEnd,encode,decode,chooseShot,aimAt} from './game.mjs';
import {rink} from './rink.mjs';

const $=id=>document.getElementById(id);
const board=rink($('ice')), key='button-ice.match.v1';
const names={red:'珊瑚队',blue:'海蓝队'};
let game=fresh(), preview=null, replayIndex=null, active=false, auto=false, epoch=0;
let angle=0,power=42,spin=0,lastLine='',zoom=false;
let reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
$('fast').checked=reduced;
try {const saved=localStorage.getItem(key);if(saved)game=decode(JSON.parse(saved));}
catch { $('message').textContent='存档未能读取，当前显示新比赛。'; }

function save(){try{localStorage.setItem(key,JSON.stringify(encode(game)));}
  catch{$('message').textContent='此浏览器无法保存进度，可使用导出保留比赛。';}}
const readShot=()=>({angle,power,spin});
const resultText=r=>r.team ? names[r.team]+'得 '+r.points+' 分' : '空局 · 双方 0 分';
const formatAngle=value=>(value>0?'+':'')+value+'°';
function totals(g){const t={red:0,blue:0};for(const r of g.ends)if(r.team)t[r.team]+=r.points;return t;}
function replayState(index){return decode({...encode(game),shots:game.log.slice(0,index),advanced:index>6});}
function shown(){return replayIndex===null?game:replayState(replayIndex);}
function graphics(g,stones=g.stones,trace=null,ghost=null){
  board.draw({stones,trace,ghost,team:sideToPlay(g),outline:!active});
}
function message(text){$('message').textContent=text;}
function replayFocus(){
  const focused=document.activeElement;
  return $('summary').contains(focused) ? focused.id : '';
}
function restoreReplayFocus(id){
  if(!id||document.activeElement!==document.body)return;
  const control=$(id);
  if(control&&!control.disabled)control.focus({preventScroll:true});
  else if(!active&&replayIndex!==null)$('action').focus({preventScroll:true});
}
function render(){
  const focused=replayFocus();
  const g=shown(), side=sideToPlay(g), over=matchOver(g), endOver=g.turn===6, watching=replayIndex!==null;
  const tally=totals(g), current=score(g.stones);
  $('redScore').textContent=tally.red;$('blueScore').textContent=tally.blue;
  $('endNo').textContent='0'+g.end+' / 02';
  $('situation').textContent=g.stones.length ? '营内形势 · '+resultText(current) : '营内无壶';
  $('hammer').textContent='后手 · '+names[g.hammer];
  $('angleVal').textContent=formatAngle(angle);$('powerVal').textContent=power+' / 100';
  $('angle').value=angle;$('power').value=power;
  for(const btn of document.querySelectorAll('[data-spin]'))btn.setAttribute('aria-pressed',String(+btn.dataset.spin===spin));
  const hasInput=!watching&&!endOver&&!over;
  document.querySelector('.linemark').hidden = !(hasInput && side === 'red' && !active);
  $('controls').hidden=!hasInput;$('summary').hidden=hasInput;
  for(const el of $('controls').querySelectorAll('button,input'))el.disabled=active||side==='blue';
  $('turnPill').textContent=watching?'回放':over?'已完赛':endOver?'本局结束':'第 '+(g.turn+1)+' / 6 投';
  $('ctlTag').textContent=watching?'REPLAY':endOver?'SCORECARD':'DELIVERY';
  $('ctlTitle').textContent=watching?'逐投回放':over?'比赛结束':endOver?'本局结算':side==='red'?'你的投壶':'电脑投壶';
  $('hint').textContent=watching?'按照原始角度、力度与旋向重算。':over?'两局总分已确定。':endOver?'金边标出本局的得分壶。':
    side==='red'?'点击冰面瞄准，或用滑杆微调。':'海蓝队正在比较靠营与击打线路。';
  if(watching){
    $('summary').innerHTML='<p>第 <b>'+replayIndex+'</b> / '+game.log.length+' 投</p><div class="replaytools"><button id="prev">上一投</button><button id="next">下一投</button><button id="all">'+(auto?'暂停':'连续回放')+'</button></div>';
    $('prev').disabled=active||replayIndex===0||auto;$('next').disabled=active||replayIndex===game.log.length||auto;
    $('all').disabled=replayIndex===game.log.length&&!auto;
    $('prev').onclick=()=>{replayIndex--;lastLine='';render();};
    $('next').onclick=()=>playRecorded();$('all').onclick=()=>{auto=!auto;render();if(auto&&!active)playRecorded();};
  } else if(endOver) {
    const result=g.ends.at(-1);
    const verdict=tally.red===tally.blue?'双方握手言和':tally.red>tally.blue?'珊瑚队获胜':'海蓝队获胜';
    $('summary').innerHTML='<p>第 '+g.end+' 局 · '+resultText(result)+'</p><p><b>'+(over?verdict:'下一局后手 · '+names[result.team==='red'?'blue':result.team==='blue'?'red':g.hammer])+'</b></p>';
  }
  $('action').innerHTML=(watching?'返回比赛':over?'回看比赛':endOver?'进入第二局':active?'滑行中':side==='red'?'投出冰壶':'电脑思考中')+' <span>→</span>';
  $('action').disabled=(!watching&&active)||(!watching&&!endOver&&side==='blue');
  $('replayBtn').disabled=active||watching||!game.log.length;
  $('exportBtn').disabled=!game.log.length;$('importBtn').disabled=active||watching;
  $('restart').disabled=active||watching;
  const previous=g.log.at(-1);
  $('logLine').textContent=lastLine || (previous?'上次投掷 · '+describe(previous):'等待第一投。珊瑚队先手，海蓝队持后手壶。');
  $('scoreSheet').textContent=g.ends.map(r=>'第 '+r.end+' 局　'+resultText(r)).join('　｜　');
  restoreReplayFocus(focused);
  if(!active)graphics(g,g.stones,null,hasInput&&side==='red'?readShot():null);
}
function describe(s){return formatAngle(s.angle)+' · 力度 '+s.power+' · '+({'-1':'左旋','0':'直推','1':'右旋'}[s.spin]);}
function cancel(){epoch++;active=false;auto=false;preview=null;}
function animate(g,result,token){
  if(reduced){graphics(g,result.stones);return Promise.resolve();}
  const duration=$('fast').checked?180:Math.max(550,result.ticks*3.6);
  return new Promise(resolve=>{
    const start=performance.now(), trail=[],id=g.end+'-'+(g.turn+1);
    let lastIndex=-1;
    function frame(now){
      if(token!==epoch){resolve();return;}
      // The browser's frame timestamp can precede a click in that same frame.
      const pos=Math.max(0,Math.min(1,(now-start)/duration));
      const index=Math.min(result.frames.length-1,Math.floor(pos*(result.frames.length-1)));
      if(index!==lastIndex){
        for(let i=lastIndex+1;i<=index;i++){const point=result.frames[i].find(s=>s.id===id);if(point)trail.push(point);}
        lastIndex=index;graphics(g,result.frames[index],trail);
      }
      if(pos===1)resolve();else requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  });
}
async function deliver(shot,label){
  if(active||replayIndex!==null||game.turn===6)return;
  const prior=game,token=epoch;active=true;
  const {next,result}=submit(prior,shot,true);
  game=next;save();
  // Keep the incoming side and score visible only after the shot has settled.
  $('action').disabled=true;$('action').textContent='滑行中…';
  for(const el of $('controls').querySelectorAll('input,button'))el.disabled=true;
  $('restart').disabled=true;$('importBtn').disabled=true;$('replayBtn').disabled=true;
  await animate(prior,result,token);
  if(token!==epoch)return;
  active=false;
  const removed=result.removals.map(r=>r.why).join('、');
  lastLine='第 '+prior.end+' 局第 '+(prior.turn+1)+' 投 · '+names[sideToPlay(prior)]+(label?' '+label:'')+' · '+describe(shot)+
    ' · '+(result.hits.length?'发生 '+result.hits.length+' 组碰撞':'无碰撞')+(removed?' · '+removed+'移除':'');
  render();scheduleComputer();
}
function scheduleComputer(){
  if(active||replayIndex!==null||game.turn===6||sideToPlay(game)!=='blue')return;
  const token=epoch,expected=game;
  setTimeout(()=>{if(token!==epoch||game!==expected||replayIndex!==null||active)return;
    const choice=chooseShot(game);deliver(choice.shot,choice.label);},$('fast').checked?30:310);
}
function beginReplay(){if(active||!game.log.length)return;cancel();replayIndex=0;lastLine='';render();}
function leaveReplay(){cancel();replayIndex=null;lastLine='';render();scheduleComputer();}
async function playRecorded(){
  if(active||replayIndex===null||replayIndex>=game.log.length)return;
  const token=epoch,index=replayIndex,focused=replayFocus();
  let g=replayState(index);if(g.turn===6)g=nextEnd(g);
  const s=game.log[index],{result}=submit(g,s,true);
  active=true;render();await animate(g,result,token);
  if(token!==epoch)return;
  active=false;replayIndex=index+1;lastLine='回放第 '+replayIndex+' 投 · '+names[sideToPlay(g)]+' · '+describe(s);
  if(replayIndex===game.log.length)auto=false;
  render();restoreReplayFocus(focused);if(auto)playRecorded();
}
$('action').onclick=()=>{
  if(replayIndex!==null){leaveReplay();return;}
  if(matchOver(game)){beginReplay();return;}
  if(game.turn===6){game=nextEnd(game);save();lastLine='';render();scheduleComputer();return;}
  if(sideToPlay(game)==='red')deliver(readShot());
};
$('angle').oninput=e=>{angle=+e.target.value;render();};$('power').oninput=e=>{power=+e.target.value;render();};
for(const btn of document.querySelectorAll('[data-spin]'))btn.onclick=()=>{spin=+btn.dataset.spin;render();};
$('ice').onclick=e=>{if(active||game.turn===6||replayIndex!==null||sideToPlay(game)!=='red')return;
  const [x,y]=board.point(e.clientX,e.clientY);angle=aimAt(x,y);render();};
$('zoom').onclick=()=>{zoom=!zoom;board.setZoom(zoom);$('zoom').textContent=zoom?'显示全场':'放大营圈';$('zoom').setAttribute('aria-pressed',String(zoom));};
$('rulesBtn').onclick=()=>$('rules').showModal();
for(const b of document.querySelectorAll('dialog .close'))b.onclick=()=>b.closest('dialog').close();
$('restart').onclick=()=>$('confirmNew').showModal();
$('newOk').onclick=()=>{cancel();game=fresh();replayIndex=null;lastLine='';angle=0;power=42;spin=0;save();$('confirmNew').close();message('新比赛已开始。');render();};
$('replayBtn').onclick=beginReplay;
$('exportBtn').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(encode(game),null,2)+'\n'],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='button-ice-match.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);message('已导出 '+game.log.length+' 投。');};
$('importBtn').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try {
    if(f.size>32000)throw Error('文件超过 32 KB');
    const imported=decode(JSON.parse(await f.text()));
    cancel();game=imported;replayIndex=null;lastLine='';save();render();scheduleComputer();message('已载入 '+game.log.length+' 投。');
  }catch(err){message('导入失败：'+err.message);}
  e.target.value='';
};
render();scheduleComputer();
