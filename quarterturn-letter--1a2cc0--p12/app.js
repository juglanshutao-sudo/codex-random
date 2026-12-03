'use strict';
const Q = Quarterturn;
const $ = s => document.querySelector(s);
const key = 'quarterturn-letter-draft-v1';
let draft = Q.validate(Q.example), turn = 0, mode = 'read', resumed = false;
try {
  const previous = localStorage.getItem(key);
  if (previous) { draft = Q.validate(JSON.parse(previous)); resumed = true; }
} catch (_) { /* Original sample is available when no valid browser draft exists. */ }
const names = Q.numerals;
const ord = i => '第' + names[i] + '向';
const sense = () => draft.direction === 1 ? '顺时针' : '逆时针';
const notice = s => { $('#message').textContent = s; };
function persist() {
  try { localStorage.setItem(key,JSON.stringify(draft)); $('#saveState').textContent = '本机已暂存'; }
  catch (_) { $('#saveState').textContent = '可下载手稿保存'; }
}
function fields() {
  $('#title').value = draft.title;
  $('#direction').value = draft.direction;
  $('#verses').replaceChildren();
  for (let i=0;i<4;i++) {
    const row = document.createElement('div');
    row.className = 'verse';
    row.innerHTML = '<span class="ordinal" aria-hidden="true">'+names[i]+'</span><label for="verse'+i+'">'+ord(i)+'<span id="count'+i+'" class="count"></span></label><input id="verse'+i+'" autocomplete="off" maxlength="4000" aria-describedby="count'+i+'">';
    const field = row.querySelector('input');
    field.value = draft.texts[i];
    field.addEventListener('input', () => {
      draft.texts[i] = field.value; turn=i; mode='read'; persist(); notice(''); render();
    });
    $('#verses').append(row);
  }
}
function renderPrint(valid) {
  const p=$('#printout');
  if (!valid) {
    p.innerHTML='<p class="blocked">请先完成四段原稿并修正标出的字数或字符，再打印纸样。</p>';
    return;
  }
  const title = Q.esc(draft.title || '无题');
  const ruler='<svg class="ruler" viewBox="0 0 52 4"><path d="M1 .3V3H51V.3" fill="none" stroke="black" stroke-width=".25"/></svg><span class="rulerlabel">50 mm</span>';
  p.innerHTML = ['letter','mask'].map((type,i) => {
    const desc = i===0 ? '字页保持直立。模板正面向上叠齐外方框，三角对准「一」。每向从左到右、由上到下读，空孔略过。' :
      '裁下外方框，再裁去带十字的九个小方框。将这面朝上叠在字页上。按字页外的数字由一转到四，每次转四分之一圈。';
    return '<article class="printpage"><h1>'+title+'</h1><h2>'+['字页 · 固定不转','纸窗 · 正面开孔'][i]+'　/　'+sense()+'</h2>'+Q.paper(draft,type)+'<p>'+desc+'</p>'+ruler+'<div class="paperfoot">四次开窗的信　·　A4 单面，100% 实际大小，关闭页眉页脚。　'+(i+1)+' / 2</div></article>';
  }).join('')+'<article class="proofprint"><h1>'+title+'<small>四向作者校样</small></h1>'+
    '<p>'+sense()+'　·　字页朝上。每幅的红三角是纸窗指针，数字 1–9 为读序。坐标以 A–F 表示行、1–6 表示列。</p>'+
    '<div class="proofcards">'+AuthorProof.cards(draft)+'</div><p>本页供核稿。制作成品请打印两张等比例纸样。</p></article>';
}
function render() {
  const grid=$('#grid'), cells=Q.compile(draft), active=Q.positions(draft,turn);
  const problems=draft.texts.map(Q.problem), valid=!problems.some(Boolean);
  grid.className=mode;
  grid.replaceChildren();
  const proofMode=mode==='proof';
  $('#authorproof').hidden=!proofMode;
  $('.mat').hidden=proofMode;
  $('.turnrow').hidden=proofMode;
  if(proofMode) $('#proofcards').innerHTML=AuthorProof.cards(draft,true);
  $('#printproof').disabled=!valid;
  const clicks=mode==='cut';
  const displayTurn=clicks ? 0 : turn;
  const pos=(displayTurn*draft.direction+4)%4;
  const pointer=$('#pointer');
  pointer.className='pointer '+['up','right','down','left'][pos];
  pointer.textContent=mode==='sheet' ? '' : ['▲','▶','▼','◀'][pos];
  for (let n=0;n<36;n++) {
    const open=clicks ? draft.holes.includes(n) : active.includes(n);
    const cell=document.createElement(clicks?'button':'span');
    cell.className='cell '+(mode==='sheet'?'sheetcell':open?'open':'');
    if (clicks) {
      const coordinate='第 '+(Math.floor(n/6)+1)+' 行 '+(n%6+1)+' 列';
      cell.textContent=open?'孔':'·';
      cell.setAttribute('aria-label',coordinate+'，'+(open?'已有开孔':'将同组开孔移至这里'));
      cell.setAttribute('aria-pressed',String(open));
      cell.addEventListener('click',() => {
        Q.move(draft,n); persist(); render();
        grid.children[n].focus(); notice('已将一组开孔置于'+coordinate+'，四向仍覆盖 36 格。');
      });
    } else {
      cell.textContent=(mode==='sheet'||open)?cells[n]:'';
      cell.setAttribute('aria-hidden','true');
    }
    grid.append(cell);
  }
  grid.setAttribute('role',clicks?'group':'img');
  grid.setAttribute('aria-label',clicks?'在起始方向移孔':mode==='sheet'?'混排字页，逐行 '+cells.join(' '):ord(turn)+'读到 '+active.map(n=>cells[n]).join(''));
  document.querySelectorAll('[data-mode]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.mode===mode)));
  const status=mode==='cut'?'起始纸窗 · 九个开孔':mode==='sheet'?'混排字页 · 逐行排印':'正面朝上 · '+sense();
  $('#matstate').textContent=status;
  $('#next span').textContent=draft.direction===1?'↻':'↺';
  $('#readout').innerHTML='<small>'+ord(turn)+' / '+(turn+1)+' OF 4</small>'+Q.esc(active.map(n=>cells[n]).join('') || '（空稿）');
  $('#modehelp').textContent=proofMode?'点一幅可回到该向实际试读。校样按固定字页坐标标出九个孔，换孔或反向后重新排版。':mode==='cut'?'点选新格，可移动该轨道上的唯一开孔。位置按起始纸窗显示。':mode==='sheet'?'这是固定的下层字页，可与纸样第一页逐格对照。':'按字页从左到右、由上到下读。转动上层纸窗，字页始终朝上。';
  document.querySelectorAll('.verse').forEach((row,i)=>{
    row.classList.toggle('current',i===turn);
    const count=$('#count'+i), error=problems[i];
    count.textContent=Q.units(draft.texts[i]).length+' / 9'+(error?' · '+error:'');
    count.classList.toggle('bad',!!error);
    $('#verse'+i).setAttribute('aria-invalid',String(!!error));
  });
  $('#print').disabled=!valid; $('#svg').disabled=!valid;
  renderPrint(valid);
}
function download(content,type,name) {
  const url=URL.createObjectURL(new Blob([content],{type}));
  const link=document.createElement('a');link.href=url;link.download=name;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function navigate(delta) {
  turn=(turn+delta+4)%4;mode='read';render();notice('');
}
$('#prev').addEventListener('click',()=>navigate(-1));
$('#next').addEventListener('click',()=>navigate(1));
document.querySelectorAll('[data-mode]').forEach(button=>button.addEventListener('click',()=>{
  mode=button.dataset.mode; if(mode==='cut') turn=0;render();notice('');
}));
$('#title').addEventListener('input',event=>{draft.title=event.target.value;persist();render();});
$('#direction').addEventListener('change',event=>{draft.direction=Number(event.target.value);persist();render();notice('字页已按'+sense()+'重新排字。');});
$('#save').addEventListener('click',()=>{
  download(JSON.stringify(draft,null,2)+'\n','application/json','quarterturn-letter.json');notice('已导出可再编辑的 JSON 手稿。');
});
$('#import').addEventListener('click',()=>$('#file').click());
$('#file').addEventListener('change',async event=>{
  const file=event.target.files[0];if(!file)return;
  try {
    if(file.size>65536) throw Error('所选手稿超过 64 KiB。');
    const source=await file.text();
    let incoming;
    try { incoming=JSON.parse(source); } catch (_) {throw Error('所选文件不是有效的 JSON 手稿。');}
    draft=Q.validate(incoming);turn=0;mode='read';fields();persist();render();notice('已打开手稿。');
  } catch (error) { notice(error.message); }
  event.target.value='';
});
$('#svg').addEventListener('click',()=>{download(Q.paper(draft,'mask'),'image/svg+xml','quarterturn-mask.svg');notice('已导出 180 × 180 mm 的 SVG，其中纸窗边长 140 mm。');});
$('#proofcards').addEventListener('click',event=>{
  const card=event.target.closest('[data-proof-turn]');
  if(!card) return;
  turn=Number(card.dataset.proofTurn); mode='read'; render(); $('#next').focus();
});
function printMode(name) {
  document.body.dataset.printMode=name;
  window.print();
}
$('#print').addEventListener('click',()=>printMode('letter'));
$('#printproof').addEventListener('click',()=>printMode('proof'));
window.addEventListener('afterprint',()=>delete document.body.dataset.printMode);
fields();render();$('#saveState').textContent=resumed?'已恢复本机手稿':'原创样稿';
