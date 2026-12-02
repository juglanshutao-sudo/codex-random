import {NAMES,AGES,ACTIONS,SEASONS,available,coord,initial,readRecord,settle,shade,step,turn,outcome} from './engine.mjs';
import {choose} from './rival.mjs';
import {restComparison} from './review.mjs';
const $ = id => document.getElementById(id);
const KEY='canopy-council-v1';
const fresh = mode => ({game:'canopy-council',version:1,mode,moves:[]});
let record=fresh('solo'), states=[initial()], cursor=null, selected=10, timer=null, saveNote='本机自动存档', startup='';
try {
  const raw=localStorage.getItem(KEY);
  if (raw) ({record,states}=readRecord(JSON.parse(raw)));
} catch { startup='本机存档无法读取。已打开新棋盘，可从棋谱文件恢复。'; }
const live = () => states.at(-1);
const viewed = () => cursor===null?live():states[cursor];
const cpu = () => record.mode==='solo' && turn(live())===1 && !live().finished;
const interactive = () => cursor===null && !live().finished && !cpu();
const dialog = $('dialog');
const roman = ['Ⅰ','Ⅱ','Ⅲ','Ⅳ'];
function save(){
  try {localStorage.setItem(KEY,JSON.stringify(record));saveNote='已存至本机';}
  catch {saveNote='本机未能存档';$('notice').textContent='存储不可用，请在「棋谱」导出文件。';}
}
function renderBoard(s) {
  const player=turn(s);
  $('board').classList.toggle('red-seeds',player===1);
  $('legendSeed').lastElementChild.textContent=s.finished?'终局已封盘':NAMES[player]+'可播';
  for (let i=0;i<25;i++){
    const button=$('board').children[i], t=s.board[i], shadows=shade(s.board,i);
    const open=available(s,i).includes('sow');
    button.className=['cell',shadows>=2?'heavy':'',selected===i?'selected':'',t?.player===1?'red':''].join(' ');
    button.setAttribute('aria-pressed',String(selected===i));
    button.setAttribute('aria-label',[coord(i),t?NAMES[t.player]+AGES[t.age]:'空地',shadows+' 重荫',
      open?NAMES[player]+'可播':'',i===10?'青杉苗圃':i===14?'赤枫苗圃':''].filter(Boolean).join('，'));
    button.innerHTML=(t?'<img alt="" src="assets/tree-'+t.player+'-'+t.age+'.png"><small>'+roman[t.age]+'</small>':
      open?'<i class="mark"></i>':'')+([10,14].includes(i)?'<span class="plotnursery" aria-hidden="true">⌑</span>':'');
  }
}
function describe(s,i) {
  const tree=s.board[i], sh=shade(s.board,i);
  const masks=[0,1].filter(p=>s.seeds[i]&(1<<p)).map(p=>NAMES[p]).join('、');
  if (s.finished) return '终局定格。相邻树冠 '+sh+' 株。';
  if (!tree) return (sh>=2?'有 '+sh+' 株相邻树冠，封荫禁止播种。':masks?'本季有'+masks+'种子。':'本季无落籽。')+
    (sh<2?'相邻树冠 '+sh+' 株。':'');
  if (tree.age<2) return (sh>=2?'双荫阻滞，本季停止生长。':'季末自然长为'+AGES[tree.age+1]+'。')+'相邻树冠 '+sh+' 株。';
  return '按当前邻荫，季末结 '+Math.max(0,2-sh)+' 分。'+(tree.age===3?'结算后老冠倒伏。':'随后进入老冠。');
}
function fmtMove(m){return ACTIONS[m.type]+(m.type==='rest'?'':' '+coord(m.i));}
function reportMarkup(s) {
  if (!s.lastSeason) {
    const forecast=settle(s).lastSeason.gain;
    return '<h3>首季收成预估</h3><p class="report">青杉 +'+forecast[0]+' 分　·　赤枫 +'+forecast[1]+' 分</p><p>按当前林地估算。抚育幼树可使它赶上本季结籽。</p>';
  }
  const v=s.lastSeason;
  return '<h3>第 '+v.season+' 季收成</h3><p class="report">青杉 +'+v.gain[0]+' 分　·　赤枫 +'+v.gain[1]+' 分</p><p>结实树冠 '+v.drops.join(' / ')+' 株。新种子落在各自两步以内的林格。</p><button class="textbtn" id="inspectSeason">逐树查看</button>';
}
function render(){
  const s=viewed(), p=turn(s), hist=cursor!==null, tree=s.board[selected];
  $('season').innerHTML='<strong>第 '+s.season+' 季</strong><div><small>SEASON '+String(s.season).padStart(2,'0')+' / 06</small><span class="ticks">'+
    Array.from({length:SEASONS},(_,i)=>'<i class="'+(i+1<s.season||s.finished?'past':i+1===s.season?'now':'')+'"></i>').join('')+'</span></div>';
  $('mode').textContent=record.mode==='solo'?'人机对局':'同屏双人';
  $('teams').innerHTML=NAMES.map((name,k)=>'<div class="team '+(k?'red':'')+'"><img alt="" src="assets/tree-'+k+'-2.png"><b>'+name+'</b><strong>'+s.scores[k]+'</strong></div>').join('');
  renderBoard(s);
  $('turn').textContent=hist?'棋谱回放':s.finished?'六季结束':NAMES[p]+(cpu()?'正在思考':'行动');
  document.querySelector('.lamp').classList.toggle('red',p===1);
  $('tick').textContent=hist?'第 '+cursor+' / '+record.moves.length+' 手':s.finished?'终局':'季内 '+(s.ply+1)+' / 4 手';
  $('selection').innerHTML=s.finished&&!hist?'<div class="picktitle"><h3 class="result">'+outcome(s)+'</h3></div><p class="detail">六季结籽总分 '+s.scores.join(' 比 ')+'。</p>':
    '<div class="picktitle"><span class="coordinate">'+coord(selected)+'</span><h3>'+(tree?NAMES[tree.player]+' · '+AGES[tree.age]:'空地')+'</h3></div><p class="detail">'+describe(s,selected)+'</p>';
  const actions=$('actions');
  actions.replaceChildren();
  const add=(title,fn,major=true,id='')=>{const b=document.createElement('button');b.textContent=title;b.className=major?'major':'secondary';b.id=id;b.onclick=fn;actions.append(b);};
  if (!hist && s.finished){ add('再开一局',newDialog);add('回放本局',()=>startReplay(0),false); }
  else if (interactive()){
    const choices=available(s,selected);
    for (const [k,type] of choices.entries()) add(ACTIONS[type]+' '+coord(selected),()=>play({type,i:selected}),k===0,'act-'+type);
    if (!choices.length) actions.textContent='可选带叶标的空格，或自己的树。';
  }
  $('rest').disabled=!interactive(); $('saved').textContent=saveNote;
  $('account').innerHTML=reportMarkup(s);
  if ($('inspectSeason')) $('inspectSeason').onclick=()=>seasonDialog(s.lastSeason);
  $('replay').hidden=!hist;
  if (hist){
    $('replayResult').hidden=!s.finished;
    $('replayResult').textContent=s.finished?outcome(s)+' · 青杉 '+s.scores[0]+'，赤枫 '+s.scores[1]:'';
    $('slider').max=record.moves.length;$('slider').value=cursor;
    $('prev').disabled=cursor===0;$('next').disabled=cursor===record.moves.length;
    $('rLabel').textContent=cursor===0?'开局布置':('第 '+cursor+' 手 · '+NAMES[turn(states[cursor-1])]+' · '+fmtMove(record.moves[cursor-1]));
    reviewTools();
  }
}

function treeText(t){return t?NAMES[t.player]+AGES[t.age]:'空地';}
function variationText(result){
  if(result.kind==='unfinished') return '<p>本季还缺 '+result.missing+' 手，季末收成尚未确定。</p>';
  if(result.kind==='blocked') return '<p>替换后，第 '+result.ply+' 手「'+fmtMove(result.move)+'」已不合法。本季棋谱在这里分叉，收成无法直接比较。</p>';
  const rows=NAMES.map((name,i)=>'<tr><th scope="row">'+name+'</th><td>+'+result.actual[i]+'</td><td>+'+result.alternative[i]+'</td></tr>').join('');
  const land=result.land.map(t=>coord(t.i)+' '+treeText(t.actual)+' → '+treeText(t.alternative)).join('，') || '相同';
  const seedLines=[];
  result.seeds.forEach((diff,p)=>{
    if(diff.originalOnly.length) seedLines.push(NAMES[p]+'仅原谱有种 '+diff.originalOnly.map(coord).join('、'));
    if(diff.alternativeOnly.length) seedLines.push(NAMES[p]+'仅休整有种 '+diff.alternativeOnly.map(coord).join('、'));
  });
  return '<table><caption>第 '+result.season+' 季结籽</caption><thead><tr><th>阵营</th><th>原谱</th><th>若休整</th></tr></thead><tbody>'+rows+
    '</tbody></table><p><b>季末林格</b>　'+land+'。</p><p><b>落籽范围</b>　'+(seedLines.join('。')||'两条路径相同')+'。</p>';
}
function reviewTools() {
  const links=$('seasonLinks');
  links.replaceChildren();
  const completed=Math.floor(record.moves.length/4);
  if(completed){
    const label=document.createElement('span');label.textContent='跳到季末';links.append(label);
    for(let k=1;k<=completed;k++){
      const b=document.createElement('button');b.textContent='第 '+k+' 季';
      b.setAttribute('aria-pressed',String(k*4===cursor));
      b.onclick=()=>startReplay(k*4);links.append(b);
    }
  }
  const pane=$('variation');pane.replaceChildren();
  if(cursor===0 || record.moves[cursor-1].type==='rest')return;
  const details=document.createElement('details');
  const summary=document.createElement('summary');
  summary.textContent='如果第 '+cursor+' 手改为休整';
  const body=document.createElement('div');details.append(summary,body);pane.append(details);
  details.ontoggle=()=>{
    if(!details.open || body.childElementCount)return;
    body.innerHTML='<p class="smalllabel">保留本季后续原谱行动，比较这一季结束时的差异。</p>'+variationText(restComparison(record,states,cursor));
  };
}
function autoSelect(){
  const s=live();
  if (!s.finished && !available(s,selected).length) {
    const i=s.board.findIndex((_,i)=>available(s,i).includes('sow'));
    if(i>=0) selected=i;
  }
}
function play(m){
  const next=step(live(),m);
  record.moves.push(m);states.push(next);
  autoSelect();save();render();schedule();
}
function schedule(){
  clearTimeout(timer);
  if (cpu() && cursor===null && !dialog.open)
    timer=setTimeout(()=>{if(cpu() && cursor===null && !dialog.open) play(choose(live()));},550);
}
function show(title,html){
  clearTimeout(timer);
  $('dlgTitle').textContent=title;$('dlgContent').innerHTML=html;
  if (!dialog.open) dialog.showModal();
}
function newDialog(){
  show('新对局','<p>开局有两株成冠、两株幼树。青杉先行，每季各走两手。</p><p class="smalllabel">开始后将替换本机对局。现有棋谱可先导出。</p><div class="dlgbuttons"><button class="major" id="solo">对弈电脑</button><button id="duo">同屏双人</button></div>');
  for(const mode of ['solo','duo']) $(mode).onclick=()=>{
    record=fresh(mode);states=[initial()];selected=10;cursor=null;$('notice').textContent='';
    save();dialog.close();render();schedule();};
}
function seasonDialog(v){
  show('第 '+v.season+' 季 · 林木清点','<p>下列树木按季末行动后的同一棋盘结算。</p><ul>'+
    v.changes.map(t=>'<li>'+coord(t.i)+' '+NAMES[t.player]+' · '+AGES[t.age]+' → '+(t.nextAge===null?'倒伏':AGES[t.nextAge])+
      '，邻荫 '+t.shadows+'，结籽 +'+t.fruit+'</li>').join('')+'</ul>');
}
function guide(){
  show('林地手册','<p><strong>目标</strong>　六季后，累计结籽分高者获胜。同分为平局。</p><h3>选择一格，再行动</h3><ul><li><b>播种</b>　叶标是本方有种、邻荫小于 2 的空地。播下新苗。</li><li><b>抚育</b>　让光照足够的己方新苗或幼树立刻长一级。</li><li><b>疏伐</b>　移走一株己树，立刻改变周围光照。也可休整。</li></ul><h3>季末如何变化</h3><p>双方各两手，每季轮换先手。四向邻格中，每株成冠或老冠提供 1 荫。达到 2 荫就封闭播种，幼龄停止长大。</p><p>以季末同一张棋盘计算。新苗 → 幼树 → 成冠 → 老冠 → 空地。成冠与老冠当季分别按 0 / 1 / ≥2 邻荫得 2 / 1 / 0 分，随后变老或倒伏。</p><p>有分的树向横纵合计 1 至 2 步的格子撒种，替换上季种带。每季青杉在 A3、赤枫在 E3 还各有固定种源。选择任一格可查状态。</p>');
}
function startReplay(index){
  cursor=index;
  const move=record.moves[index-1];
  if(move && move.type!=='rest')selected=move.i;
  clearTimeout(timer);if(dialog.open)dialog.close();render();
  $('replay').scrollIntoView({block:'nearest'});
}
function exportRecord(){
  const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='canopy-council-'+record.moves.length+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
function archive(){
  show('对局棋谱','<p>已走 '+record.moves.length+' 手。棋谱保存开局模式与行动顺序，可逐手重建林地。</p><div class="dlgbuttons"><button class="major" id="watch">从首手回放</button><button id="export">导出 JSON</button><button id="import">导入棋谱</button><input type="file" accept=".json,application/json" id="file" hidden></div><p id="ioError" role="alert" class="dialogerr"></p><ol class="pastmoves">'+
    record.moves.map((m,i)=>'<li>'+NAMES[turn(states[i])]+' · '+fmtMove(m)+'</li>').join('')+'</ol>');
  $('watch').onclick=()=>startReplay(0);$('export').onclick=exportRecord;
  $('import').onclick=()=>$('file').click();
  $('file').onchange=async e=>{
    const file=e.target.files[0];if(!file)return;
    try{
      if(file.size>64000)throw Error('文件超过 64 KB。');
      const loaded=readRecord(JSON.parse(await file.text()));
      show('导入已验证','<p>共 '+loaded.record.moves.length+' 手，'+(loaded.record.mode==='solo'?'人机':'双人')+'对局。导入将替换本机当前棋谱。</p><div class="dlgbuttons"><button id="confirmImport" class="major">导入并查看</button><button id="cancelImport">取消</button></div>');
      $('cancelImport').onclick=archive;
      $('confirmImport').onclick=()=>{({record,states}=loaded);selected=10;save();startReplay(record.moves.length);};
    }catch(err){$('ioError').textContent='导入失败。'+(err instanceof SyntaxError?'JSON 格式错误。':err.message);e.target.value='';}
  };
}
for(let i=0;i<25;i++){
  const b=document.createElement('button');b.type='button';b.className='cell';
  b.onclick=()=>{selected=i;render();};
  b.onkeydown=e=>{
    const delta={ArrowRight:1,ArrowLeft:-1,ArrowUp:-5,ArrowDown:5}[e.key];if(!delta)return;
    const j=i+delta;if(j<0||j>24||(Math.abs(delta)===1&&Math.floor(j/5)!==Math.floor(i/5)))return;
    e.preventDefault();selected=j;render();$('board').children[j].focus();};
  $('board').append(b);
}
$('guide').onclick=guide;$('new').onclick=newDialog;$('archive').onclick=archive;
$('closeDialog').onclick=()=>dialog.close();dialog.addEventListener('close',schedule);
$('rest').onclick=()=>{if(interactive())play({type:'rest'});};
$('slider').oninput=e=>startReplay(Number(e.target.value));
$('prev').onclick=()=>startReplay(Math.max(0,cursor-1));$('next').onclick=()=>startReplay(Math.min(record.moves.length,cursor+1));
$('exitReplay').onclick=()=>{cursor=null;autoSelect();render();schedule();};
$('notice').textContent=startup;autoSelect();render();schedule();
