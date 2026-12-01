import {BOARDS,initial,legal,place,replay,suggest,pack,unpack,tracePool} from './engine.mjs';
import {draw,edgeName,nearest,showRoute} from './chart.mjs';

const $ = id => document.getElementById(id), names=['朱珊瑚','青海藻'], storeKey='reef-mosaic.save.v1';
let board=BOARDS[0], first=0, mode='solo', state=initial(board), cursor=null, selected=null, timer;
let storageNotice='', pool=0;
try {
  const s=localStorage.getItem(storeKey);
  if(s) ({board,mode,first,state}=unpack(JSON.parse(s)));
} catch {storageNotice='本地存档不可读取，已打开新局';}
function save(){
  try {localStorage.setItem(storeKey,JSON.stringify(pack(board,mode,first,state)));storageNotice='';}
  catch{storageNotice='本机存储不可用，可导出棋谱';}
}
function shown(){return cursor===null?state:replay(board,first,state.moves.slice(0,cursor).map(m=>m.edge));}
function canPlay(){return cursor===null && !state.done && (mode==='duo' || state.turn===0);}
function outcome(s){
  const [a,b]=s.scores;
  return a===b?'平局':names[a>b?0:1]+'胜';
}
function report(s){
  const m=s.moves.at(-1);
  if(!m) return '点两座礁桩之间的虚线铺礁。只有截断潮池的所有出海水路，才会得分。';
  const edge=edgeName(board,board.edges[m.edge]);
  if(m.points) return names[m.player]+'封住 '+edge+'，'+m.captured.map(i=>board.faces[i].id).join('、')+' 池与外海断开，共得 '+m.points+' 分。';
  return names[m.player]+'封住 '+edge+'。未归属的潮池仍能通往外海。';
}
function setSelected(id, focus=false){
  selected=id;$('edge-list').value=id;
  for(const g of $('board').querySelectorAll('.map-edge')){
    const current=Number(g.dataset.edge)===id;
    g.classList.toggle('chosen',current);g.setAttribute('tabindex',current?'0':'-1');
    if(current && focus)g.focus();
  }
}
function boardKey(ev,id){
  if(['Enter',' '].includes(ev.key)){ev.preventDefault();play(id,true);return;}
  if(ev.key.startsWith('Arrow')){ev.preventDefault();setSelected(nearest(board,legal(board,state),id,ev.key),true);}
}
function schedule(){
  clearTimeout(timer);
  if(mode==='solo'&&state.turn===1&&!state.done&&cursor===null){
    timer=setTimeout(()=>{perform(suggest(board,state));},460);
  }
}
function perform(id,focus=false){
  if(id===null)return;
  state=place(board,state,id);selected=null;save();render();
  if(focus && canPlay())setSelected(selected,true);
  schedule();
}
function play(id,focus=false){if(canPlay() && legal(board,state).includes(id))perform(id,focus);}
function drawWithRoute(s) {
  draw($('board'),board,s,{active:canPlay(),selected,onEdge:play,onKey:boardKey});
  if(!$('route-box').open)return;
  const trace=tracePool(board,first,s,pool);
  showRoute($('board'),board,trace);
  const segments=trace.steps.map(step=>board.faces[step.from].id+' —'+board.edges[step.edge].label+'→ ').join('')+'外海';
  $('route-text').textContent=(trace.cut===null?'当前可通行。':'第 '+trace.turn+' 手封住 '+board.edges[trace.cut].label+'。封闭前的水路：')+' '+segments;
}
function render(){
  const s=shown(), review=cursor!==null, choices=legal(board,s);
  if(!choices.includes(selected))selected=choices[0]??null;
  $('chart-code').textContent='TIDAL CHART / 0'+(BOARDS.indexOf(board)+1);
  $('map-title').textContent=board.name;
  $('map-meta').textContent=board.faces.length+' 座潮池 · 总值 '+board.total+' 分';
  $('mode').textContent=review?'棋谱回放 · 第 '+cursor+' 手':(mode==='solo'?'人机对弈':'同屏双人')+' · '+(s.done?'终局':'第 '+(s.moves.length+1)+' 手');
  $('turn').textContent=s.done?outcome(s):review?(s.moves.length?'落子后的盘面':'开局盘面'):(mode==='solo'&&s.turn===1?'青海藻思考中':'轮到'+names[s.turn]);
  $('s0').textContent=s.scores[0];$('s1').textContent=s.scores[1];
  $('report-title').textContent=s.done?'潮池全部归属':s.moves.length?'上一手':'第一手怎么下';
  $('report').textContent=report(s);
  if(pool>=board.faces.length)pool=0;
  $('pool-choice').replaceChildren(...board.faces.map((f,i)=>new Option(f.id+' 池 · '+f.value+' 分'+(s.owners[i]<0?'':' · '+names[s.owners[i]]),i)));
  $('pool-choice').value=pool;
  drawWithRoute(s);
  $('edge-list').replaceChildren(...choices.map(n=>new Option(edgeName(board,board.edges[n]),n)));
  if(!choices.length)$('edge-list').append(new Option('所有潮池已结算',''));
  $('edge-list').value=selected??'';
  $('edge-list').disabled=$('place').disabled=!canPlay();
  $('history-panel').hidden=!review;
  $('history').disabled=review || state.moves.length===0;
  $('timeline').max=state.moves.length;$('timeline').value=cursor??state.moves.length;
  $('prev').disabled=cursor===0;$('next').disabled=cursor===state.moves.length;
  $('counter').textContent=(cursor??0)+' / '+state.moves.length;
  $('move-list').textContent=s.moves.map((m,i)=>(i+1)+'. '+board.edges[m.edge].label+(m.points?' (+'+m.points+')':'')).join('　');
  $('storage').textContent=storageNotice||'本机自动保存';
}
$('route-box').ontoggle=()=>drawWithRoute(shown());
$('pool-choice').onchange=e=>{pool=Number(e.target.value);drawWithRoute(shown());};
function at(n){cursor=n;selected=null;render();}
$('place').onclick=()=>play(Number($('edge-list').value));
$('edge-list').onchange=e=>setSelected(Number(e.target.value));
$('rules').onclick=()=>$('rules-box').showModal();
$('new').onclick=()=>{
  $('board-choice').value=board.id;$('mode-choice').value=mode;$('first-choice').value=first;
  $('new-box').showModal();
};
$('board-choice').replaceChildren(...BOARDS.map(b=>new Option(b.name+' · '+b.faces.length+' 池 / '+b.total+' 分',b.id)));
$('setup').onsubmit=e=>{
  e.preventDefault();clearTimeout(timer);board=BOARDS.find(b=>b.id===$('board-choice').value);
  first=Number($('first-choice').value);mode=$('mode-choice').value;state=initial(board,first);cursor=null;selected=null;
  $('new-box').close();save();render();schedule();
};
document.querySelectorAll('.dismiss').forEach(btn=>btn.onclick=()=>btn.closest('dialog').close());
$('history').onclick=()=>{clearTimeout(timer);at(state.moves.length);$('history-panel').scrollIntoView({block:'nearest'});$('timeline').focus();};
$('timeline').oninput=e=>at(Number(e.target.value));
$('prev').onclick=()=>at(Math.max(0,cursor-1));$('next').onclick=()=>at(Math.min(state.moves.length,cursor+1));
$('live').onclick=()=>{at(null);schedule();$('map-title').scrollIntoView({block:'nearest'});};
$('files').onclick=()=>{$('file-status').textContent='';$('file-box').showModal();};
$('download').onclick=()=>{
  const blob=new Blob([JSON.stringify(pack(board,mode,first,state),null,2)+'\n'],{type:'application/json'});
  const a=document.createElement('a'),url=URL.createObjectURL(blob);
  a.href=url;a.download='reef-'+board.id+'-'+state.moves.length+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  $('file-status').textContent='已生成 '+state.moves.length+' 手棋谱。';
};
$('upload').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    if(file.size>65536)throw Error('棋谱超过 64 KiB');
    const result=unpack(JSON.parse(await file.text()));clearTimeout(timer);
    ({board,mode,first,state}=result);cursor=null;selected=null;save();$('file-box').close();render();schedule();
  }catch(err){$('file-status').textContent='导入失败，当前对局已保留。'+(err instanceof SyntaxError?'文件不是有效 JSON。':err.message);}
  finally{e.target.value='';}
};
render();schedule();
