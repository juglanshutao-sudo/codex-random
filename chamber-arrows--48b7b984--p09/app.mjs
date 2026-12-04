import {tables} from './tables.mjs';
import {coord,notation,rays,slide,shots,apply,components,mobile,other,solve} from './engine.mjs';
import {choose} from './search.mjs';
import {alternatives, mainLine, branchCertificate} from './study.mjs';
import {fresh,position,validate} from './storage.mjs';

const $ = id => document.getElementById(id);
const key = 'chamber-arrows.table.v1';
const sideName = side => side === 'W' ? '白' : '黑';
let state = fresh(), message = '', saveNote = '本机自动保存';
let lastSaved = null;
let from = null, to = null, lens = false, focusCell = 0, botTimer = 0;
function readChangedSave() {
  const text = localStorage.getItem(key);
  if (text === lastSaved) return false;
  const latest = text === null ? fresh() : validate(JSON.parse(text));
  if (latest.id !== state.id) focusCell = 0;
  state = latest;
  lastSaved = text;
  clearPhase();
  return true;
}
function refreshSave() {
  // A disabled store still permits an in-memory game.
  try { return readChangedSave(); }
  catch { return false; }
}
try { readChangedSave(); }
catch { saveNote = '上次棋谱无法读取，已开启新桌。'; }
const label = Object.entries(tables).map(([id,t])=>'<option value="'+id+'">'+t.name+'</option>').join('');
$('tableChoice').innerHTML=label;
function save() {
  try {
    const text = JSON.stringify(state);
    localStorage.setItem(key,text);
    lastSaved = text;
    saveNote='本机自动保存';
  }
  catch { saveNote='本机存储不可用，可导出棋谱。'; }
}
function clearPhase() { from=null; to=null; message=''; }
function stopBot() { clearTimeout(botTimer);botTimer=0; }
function commit(m, automatic=true) {
  stopBot();
  state.history=[...state.history.slice(0,state.cursor),m];
  state.cursor++;
  clearPhase();save();render();
  if(automatic) queueBot();
}
function playBot() {
  // A queued or paused reply belongs to the position that requested it.
  if (refreshSave()) { render(); return; }
  const {board,side} = position(state);
  if (state.mode !== 'bot' || side !== 'B') return;
  const move = choose(board,side,!!tables[state.id].study);
  if (refreshSave()) { render(); return; }
  if (move) commit(move,false);
}
function queueBot() {
  const {board,side}=position(state);
  if(state.mode!=='bot' || side!=='B' || !mobile(board,side) || state.cursor!==state.history.length) return;
  stopBot();
  botTimer=setTimeout(()=>{
    botTimer=0;
    playBot();
  },280);
  render();
}
function navigate(cursor) {
  if(cursor<0||cursor>state.history.length) return;
  stopBot();state.cursor=cursor;clearPhase();save();render();
}
function activate(i) {
  const {board,side}=position(state);
  if(!mobile(board,side)) {message='本局已结束，可查看棋谱或重新开局。';render();return;}
  if(state.mode==='bot'&&side==='B') {message='轮到电脑，可让电脑应手或切换为同桌双人。';render();return;}
  message='';
  if(to!==null) {
    if(shots(board,from,to).includes(i)) {commit([from,to,i]);return;}
    message='箭只能沿畅通的直线射向空格。';
  } else if(board[i]===side) {
    if(rays(board,i).length) {from=from===i?null:i;}
    else message='这枚后已被封住，请选另一枚。';
  } else if(from!==null && rays(board,from).includes(i)) to=i;
  else message=from===null?'请先选择当前方的棋后。':'请从标出的空格中选择落点。';
  render();
}

function renderBoard(board,side,areas) {
  const field=$('board'), n=Math.sqrt(board.length);
  const hadFocus=field.contains(document.activeElement);
  const shown=to===null?board:slide(board,from,to);
  const targets=new Set(to!==null?shots(board,from,to):from===null?[]:rays(board,from));
  const last=state.history[state.cursor-1]||[];
  const ownerNames={W:'白方独占',B:'黑方独占',shared:'双方共享',vacant:'无人区'};
  field.style.setProperty('--n',n);
  field.parentElement.style.setProperty('--n',n);
  const arrowAngles=new Map();
  for(const [,landing,wall] of state.history.slice(0,state.cursor)){
    const dx=wall%n-landing%n,dy=Math.floor(wall/n)-Math.floor(landing/n);
    arrowAngles.set(wall,Math.round(Math.atan2(dy,dx)*180/Math.PI)+45);
  }
  const cells=[];
  for(let i=0;i<board.length;i++) {
    const r=Math.floor(i/n),c=i%n,p=shown[i];
    const classes=['cell',(r+c)%2?'dark':'light'];
    if(i===(to??from)) classes.push('picked');
    if(last.includes(i)) classes.push('last');
    if(targets.has(i)) classes.push('target',to!==null?'shot':'landing');
    const region=areas.regions[areas.tags[i]];
    if(lens&&region) classes.push('territory-'+region.owner);
    const name=p==='W'?'白后':p==='B'?'黑后':p==='#'?'箭墙':'空格';
    const hint=targets.has(i)? to!==null?'，可射墙':'，可滑行':'';
    const zone=lens&&region?'，'+ownerNames[region.owner]:'';
    const svg=p==='W'||p==='B'?'<svg class="piece '+p+'" aria-hidden="true"><use href="#queen"/></svg>':
      p==='#'?'<span class="wall"><svg aria-hidden="true" style="transform:rotate('+(arrowAngles.get(i)??0)+'deg)"><use href="#arrowmark"/></svg></span>':'';
    cells.push('<button class="'+classes.join(' ')+'" data-i="'+i+'" tabindex="'+(i===focusCell?0:-1)+'" aria-label="'+coord(i,n)+' '+name+hint+zone+'">'+svg+'</button>');
  }
  field.innerHTML=cells.join('');
  if(hadFocus) field.children[focusCell]?.focus({preventScroll:true});
  $('rows').innerHTML=Array.from({length:n},(_,i)=>'<span>'+(n-i)+'</span>').join('');
  $('cols').innerHTML=Array.from({length:n},(_,i)=>'<span>'+String.fromCharCode(97+i)+'</span>').join('');
  const colors={W:'#efe2b9',B:'#52735d',vacant:'#bdb4a6',shared:'#b3bfa3'};
  $('minimap').setAttribute('viewBox','0 0 '+n+' '+n);
  $('minimap').innerHTML=Array.from(board,(v,i)=>{
    const region=areas.regions[areas.tags[i]], x=i%n,y=Math.floor(i/n);
    return '<rect x="'+x+'" y="'+y+'" width="1" height="1" fill="'+(region?colors[region.owner]:'#a55035')+'" stroke="#526957" stroke-width=".03"/>'+
      ((v==='W'||v==='B')?'<circle cx="'+(x+.5)+'" cy="'+(y+.5)+'" r=".28" fill="'+(v==='W'?'#fff7da':'#233d2e')+'" stroke="#435848" stroke-width=".06"/>':'');
  }).join('');
  const totals={W:0,B:0,shared:0,vacant:0};
  areas.regions.forEach(r=>totals[r.owner]+=r.free);
  $('regionCount').textContent=areas.regions.length+' 个分区';
  $('regions').innerHTML='<strong>共享 '+totals.shared+'</strong> · 白域 '+totals.W+' · 黑域 '+totals.B+
    (totals.vacant?' · 无主 '+totals.vacant:'')+'<small>各区域空格数，按八邻接计算</small>';
}
function render() {
  const {board,side}=position(state), n=Math.sqrt(board.length), table=tables[state.id];
  const ended=!mobile(board,side), bot=state.mode==='bot'&&side==='B'&&!ended;
  const phase=to!==null?2:from!==null?1:0;
  $('tableChoice').value=state.id; $('opponent').value=state.mode;
  const turnNumber=state.cursor+Number(!ended);
  $('pieceCount').textContent='第 '+turnNumber+' 手 · '+(ended?sideName(other(side))+'方胜':sideName(side)+'方'+['选后','滑行','射墙'][phase]);
  $('turn').textContent=ended?sideName(other(side))+'方获胜':sideName(side)+'方走棋';
  $('ply').textContent='第 '+(state.cursor+Number(!ended))+' 手';
  $('stages').innerHTML=['选后','滑行','射墙'].map((t,i)=>(i?'<b aria-hidden="true">→</b>':'')+'<span class="'+(!ended&&phase===i?'active':'')+'">'+t+'</span>').join('');
  let instruction=ended?sideName(side)+'方所有棋后均无法移动。':bot?(botTimer?'电脑正在选择走法…':'电脑已暂停，可继续应手。'):
    phase===0?'点选一枚'+sideName(side)+'后，查看可滑行的位置。':phase===1?'沿直线或斜线滑至标点空格。':'从新位置射向空心圆，落箭格将永久封闭。';
  $('instruction').textContent=message||instruction;
  $('cancel').hidden=from===null;
  $('botStep').hidden=!bot||!!botTimer;
  $('map').setAttribute('aria-pressed',lens);
  $('zoneKey').hidden=!lens;
  renderBoard(board,side,components(board));
  $('undo').disabled=state.cursor===0&&from===null;
  $('redo').disabled=state.cursor===state.history.length;
  $('logCount').textContent=state.cursor+' / '+state.history.length+' 手';
  $('emptyLog').hidden=!!state.history.length;
  $('history').innerHTML=state.history.map((m,i)=>'<button class="'+(i+1===state.cursor?'here':'')+'" data-ply="'+(i+1)+'" aria-label="第 '+(i+1)+' 手 '+notation(m,n)+'">'+(i+1)+'. '+notation(m,n)+'</button>').join('');
  if(state.history.length) $('history').querySelector('.here')?.parentElement?.scrollTo({top:Math.floor((state.cursor-1)/2)*25-46});
  $('studyBox').hidden=!table.study;
  $('reviewLast').disabled=state.cursor===0;
  $('studyTitle').textContent=table.name;
  $('studyText').textContent=table.note;
  $('saveStatus').textContent=saveNote;
}
$('board').addEventListener('click',e=>{
  const cell=e.target.closest('button[data-i]');if(!cell)return;
  focusCell=Number(cell.dataset.i);activate(focusCell);
});
$('board').addEventListener('keydown',e=>{
  const n=Math.sqrt(tables[state.id].board.length), current=Number(e.target.dataset.i);
  const step={ArrowLeft:-1,ArrowRight:1,ArrowUp:-n,ArrowDown:n};
  if(e.key in step) {
    e.preventDefault();
    let next=current+step[e.key];
    if(next<0||next>=n*n||((e.key==='ArrowLeft'||e.key==='ArrowRight')&&Math.floor(next/n)!==Math.floor(current/n))) return;
    focusCell=next;
    $('board').children[current].tabIndex=-1;$('board').children[next].tabIndex=0;
    $('board').children[next].focus();
  } else if(e.key==='Escape'){clearPhase();render();}
});
$('cancel').onclick=()=>{clearPhase();render();};
$('botStep').onclick=playBot;
$('undo').onclick=()=>{if(from!==null){clearPhase();render();}else navigate(state.cursor-1);};
$('redo').onclick=()=>navigate(state.cursor+1);
$('map').onclick=()=>{lens=!lens;render();};
$('history').onclick=e=>{const b=e.target.closest('button[data-ply]');if(b)navigate(Number(b.dataset.ply));};
$('opponent').onchange=()=>{
  const mode = $('opponent').value;
  stopBot();
  refreshSave();
  state.mode=mode;
  clearPhase();save();render();queueBot();
};
const dialog=$('dialog');
function showDialog(html) {
  $('dialogBody').innerHTML=html;
  if(!dialog.open)dialog.showModal();
}
$('closeDialog').onclick=()=>dialog.close();
function start(id) {
  stopBot();state=fresh(id,state.mode);clearPhase();focusCell=0;lens=false;save();render();
}
function confirmNew(id) {
  if(!state.history.length && from===null) {start(id);return;}
  $('tableChoice').value=state.id;
  showDialog('<h2>重新摆好棋桌？</h2><p>当前棋谱会被新的 '+tables[id].name+' 棋局替换。可先导出，在其他设备上继续。</p><div class="buttons"><button id="yes">开启新局</button><button id="no">留在此局</button></div>');
  $('yes').onclick=()=>{dialog.close();start(id);};$('no').onclick=()=>dialog.close();
}
$('tableChoice').onchange=()=>confirmNew($('tableChoice').value);
$('restart').onclick=()=>confirmNew(state.id);
$('rulesButton').onclick=()=>showDialog('<h2>如何下亚马逊棋</h2><ol><li>白方先行。点选己方棋后，沿横、竖或斜线滑过任意数量的空格。</li><li>从新位置沿八个方向之一射一支箭。箭可落回或穿过刚腾出的起点。棋子与箭都不能穿过其他棋子或墙。</li><li>箭落点永久封闭，双方交换回合。轮到一方却没有可走的棋后时，对手获胜。</li></ol><p>分区图按八方向连接未封格。独占区的空格数是容量上界，有些形状无法全部走完。</p><p>棋桌菜单内有经典盘、速棋和三个原创残局。方向键在盘面移焦，回车或空格选择，Esc 取消当前半步。上一手可回看，改走会从当前位置生成新棋谱。</p><p>常规电脑从至多 180 个候选比较领地和活动度。残局电脑完整搜索所有应手。</p>');
function downloadJson(data,name) {
  const blob=new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'});
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);
  a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
$('exporter').onclick=()=>downloadJson(state,'chamber-arrows-'+state.id+'.json');
$('importer').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files[0]; if(!file)return;
  try {
    if(file.size>128*1024)throw Error('文件超过 128 KiB。');
    const imported=validate(JSON.parse(await file.text()));
    stopBot();state=imported;clearPhase();focusCell=0;lens=false;save();saveNote='已读入并保存棋谱';render();
  } catch(err){saveNote='读入失败：'+(err instanceof SyntaxError?'JSON 格式错误。':err.message);render();}
  $('file').value='';
};
function openStudy(previous=false) {
  const resumeBot=!!botTimer;
  stopBot();
  if(resumeBot) dialog.addEventListener('close',()=>queueBot(),{once:true});
  const cursor=state.cursor-Number(previous);
  const prefix=state.history.slice(0,cursor);
  const {board,side}=position({...state,cursor});
  const memo=new Map(), root=solve(board,side,memo), n=Math.sqrt(board.length);
  if(!root.move) {
    showDialog('<h2>'+sideName(other(side))+'方获胜</h2><p>当前已到终局。可关闭并选择“复盘上一手”，比较最后一着。</p>');
    return;
  }
  const rows=alternatives(board,side,memo).sort((a,b)=>
    Number(b.win)-Number(a.win) || (a.win?a.plies-b.plies:b.plies-a.plies));
  const groups=new Map();
  for (const row of rows) {
    const slideKey=row.move.slice(0,2).join(',');
    if(!groups.has(slideKey)) groups.set(slideKey,[]);
    groups.get(slideKey).push(row);
  }
  const played=previous?state.history[cursor]:null;
  let selected=rows.find(r=>played?r.move.join()===played.join():
    (from===null||r.move[0]===from)&&(to===null||r.move[1]===to)) || rows[0];
  const winnerName=win=>sideName(win?side:other(side));
  const summary=(win,plies)=>winnerName(win)+'胜 · '+plies+' 手';
  const slideOptions=[...groups].map(([k,options])=>{
    const [a,b]=options[0].move;
    return '<option value="'+k+'">'+coord(a,n)+' → '+coord(b,n)+'</option>';
  }).join('');
  showDialog('<div class="review-title"><span class="eyebrow">'+(previous?'实战复盘':'候选着比较')+' · 第 '+(cursor+1)+' 手</span><h2 id="branchWinner"></h2></div>'+
    '<div class="slide-choice"><label for="compareSlide">'+sideName(side)+'后滑行</label><select id="compareSlide">'+slideOptions+'</select></div>'+
    '<div id="wallChoices" class="wall-choices" role="group" aria-label="比较箭墙落点"></div>'+
    '<p class="best-line">原局最优 <b>'+notation(root.move,n)+'</b>　'+summary(root.win,root.distance)+'</p>'+
    '<div class="preview"><div id="studyBoard" aria-label="变化预览棋盘"></div><div><b id="previewStep"></b><p id="previewCaption" aria-live="polite"></p>'+
    '<div class="preview-nav"><button id="branchBack" aria-label="预览前一步">‹</button><button id="branchNext" aria-label="预览后一步">›</button></div></div></div>'+
    '<div class="buttons"><button id="loadLine">载入这条变化</button><button id="downloadBranch">下载所选着证书</button></div>'+
    '<p class="proof-foot"><a href="examples/certificates.json" download>三道原题的证书</a></p>');
  let frame=1, line=[];
  function preview() {
    let shown=board, turn=side;
    for(let i=0;i<frame;i++) {shown=apply(shown,line[i]);turn=other(turn);}
    const mark=frame?line[frame-1]:[];
    $('studyBoard').innerHTML=Array.from(shown,(p,i)=>{
      const token=p==='W'||p==='B'?'<svg class="piece '+p+'" aria-hidden="true"><use href="#queen"/></svg>':p==='#'?'<span aria-hidden="true">×</span>':'';
      return '<span class="mini-cell '+(p==='#'?'blocked ':'')+(mark.includes(i)?'marked':'')+'" aria-label="'+coord(i,n)+' '+({W:'白后',B:'黑后','#':'墙','.':'空格'})[p]+'">'+token+'</span>';
    }).join('');
    $('previewStep').textContent='变化 '+frame+' / '+line.length;
    $('previewCaption').textContent=frame===0?'起始局面，'+sideName(side)+'方走棋。':
      sideName(other(turn))+' '+notation(line[frame-1],n)+'。'+(frame===line.length?sideName(turn)+'方无着。':'轮到'+sideName(turn)+'方。');
    $('branchBack').disabled=frame===0;$('branchNext').disabled=frame===line.length;
  }
  function selectRow(row) {
    selected=row;
    const slideKey=row.move.slice(0,2).join(',');
    $('compareSlide').value=slideKey;
    $('wallChoices').innerHTML=groups.get(slideKey).map(opt=>{
      const wall=opt.move[2], actual=played?.join()===opt.move.join();
      return '<button data-wall="'+wall+'" aria-pressed="'+(wall===row.move[2])+'"><b>射 '+coord(wall,n)+'</b>'+
        (actual?'<em>实战</em>':'')+'<small>'+summary(opt.win,opt.plies)+'</small></button>';
    }).join('');
    $('branchWinner').textContent=winnerName(row.win)+'方可强制获胜';
    line=[row.move,...mainLine(apply(board,row.move),other(side),memo)];
    frame=1;preview();
  }
  $('compareSlide').onchange=e=>selectRow(groups.get(e.target.value)[0]);
  $('wallChoices').onclick=e=>{
    const button=e.target.closest('[data-wall]');if(!button)return;
    selectRow(groups.get($('compareSlide').value).find(r=>r.move[2]===Number(button.dataset.wall)));
    $('wallChoices').querySelector('[aria-pressed="true"]').focus({preventScroll:true});
  };
  $('branchBack').onclick=()=>{if(frame>0){frame--;preview();}};
  $('branchNext').onclick=()=>{if(frame<line.length){frame++;preview();}};
  $('loadLine').onclick=()=>{
    state.history=[...prefix,...line];state.cursor=cursor;state.mode='local';
    clearPhase();save();dialog.close();message='变化已载入，点“下一手”逐手复演。';render();
  };
  $('downloadBranch').onclick=()=>{
    const data=branchCertificate(state.id,prefix,board,side,selected.move);
    downloadJson(data,'chamber-arrows-'+state.id+'-turn-'+(cursor+1)+'-arrow-'+coord(selected.move[2],n)+'.json');
  };
  selectRow(selected);
}
$('certificate').onclick=()=>openStudy();
$('reviewLast').onclick=()=>openStudy(true);
render();
if(state.cursor===state.history.length)queueBot();
