'use strict';
const $ = id => document.getElementById(id);
const E = LetterEngine, books = LetterCollection;
let book = 0, way = 0, marks, cuts, sealed, history = [], highlight = -1, step = 0;
let edition = null;
const bookData = () => books[book];
const face = () => bookData().readings[way];
const free = () => way === 2;
const sideName = s => s === 0 ? '朱笺' : '青笺';
function el(tag, cls, content) {
  const x = document.createElement(tag);
  if(cls) x.className = cls;
  if(content !== undefined) x.textContent = content;
  return x;
}
function option(value, label) { return new Option(label, String(value)); }
function key() { return 'remainder-letter/1/' + book + '/' + way; }
function snap() { return { marks:marks.slice(), cuts:[...cuts], sealed }; }
function keep() {
  try { localStorage.setItem(key(), JSON.stringify(snap())); } catch {}
}
function remember() {
  history.push(snap());
  if(history.length > 150) history.shift();
}
function initial() {
  marks = Array.from(bookData().source, (_, i) => i < 2);
  cuts = new Set(); sealed = false; step = 0; highlight = -1;
}
function restore(draft) {
  if(!draft || !Array.isArray(draft.marks) || draft.marks.length !== Array.from(bookData().source).length
    || draft.marks.some(x => typeof x !== 'boolean') || !Array.isArray(draft.cuts)) return false;
  marks = draft.marks.slice();
  cuts = new Set(draft.cuts.filter(i => Number.isInteger(i) && i >= 0 && i < marks.length));
  sealed = draft.sealed === true && valid();
  step = sealed ? marks.length : 0;
  return true;
}
function loadBoard() {
  initial(); history = [];
  let recovered = false;
  try { recovered = restore(JSON.parse(localStorage.getItem(key()))); } catch {}
  const d = bookData();
  $('title').textContent = d.name;
  $('origin').textContent = d.place + '  /  ' + d.date;
  drawStamp(book,d.place);
  $('clue').textContent = free() ? '自由落笔：分好两封信，再点笺中某字，在它后面断行。' : face().clue;
  $('status').textContent = sealed ? '两封信已经合印，可在下方复演。' : recovered ? '已续上这份读法的草稿。' : '起稿已圈头两个字，每一字均可换边。';
  render();
}
function sides() { return E.read(bookData().source, marks); }
function sideText(side) { return side.map(x=>x.text).join(''); }
function shownRows(entries, side) {
  if(free()) return E.lineate(entries,cuts);
  const lengths = (side === 0 ? face().pa : face().pb).map(p => Array.from(p).length);
  let cursor = 0;
  const rows = lengths.map(n => { const row = entries.slice(cursor,cursor+n);cursor+=n;return row; });
  if(cursor < entries.length) rows.push(entries.slice(cursor));
  return rows;
}
function valid() {
  const both = sides();
  if(free()) return both.every(s=>s.length);
  return both.every((s,i) => E.fits(sideText(s), (i === 0 ? face().pa : face().pb).join('')));
}
function edit(message) {
  sealed = false; step=0; highlight=-1;
  $('status').textContent = message;
  keep();render();
}
function move(index) {
  remember();marks[index] = !marks[index];cuts.delete(index);
  edit('第 ' + (index+1) + ' 位「' + Array.from(bookData().source)[index] + '」已交给' + sideName(marks[index]?0:1) + '。');
  $('original').children[index].focus({preventScroll:true});
}
function render() {
  const d = bookData(), both = sides(), grid = $('original');
  grid.replaceChildren();
  Array.from(d.source).forEach((c,i) => {
    const b = el('button','glyph '+(marks[i]?'a':'b')+(i===highlight?' hinted':''),c);
    if (i===highlight) b.dataset.badge = (i+1)+'→'+(marks[i]?'青':'朱');
    b.setAttribute('aria-label','第 '+(i+1)+' 位 '+c+'，'+sideName(marks[i]?0:1));
    b.setAttribute('aria-pressed',String(marks[i]));
    b.onclick = () => move(i);
    b.onkeydown = event => {
      const cols=getComputedStyle(grid).gridTemplateColumns.split(' ').length;
      const delta = {ArrowRight:1,ArrowLeft:-1,ArrowDown:cols,ArrowUp:-cols}[event.key];
      if(delta!==undefined){event.preventDefault();grid.children[Math.max(0,Math.min(marks.length-1,i+delta))].focus();}
    };
    grid.append(b);
  });
  $('twins').replaceChildren();
  both.forEach((entries, side) => {
    const card = el('article',side?'cardB':'cardA');
    const head = el('div','cardhead');
    head.append(el('h3','',sideName(side)),el('span','',entries.length+' 字位'));
    if (highlight >= 0 && Number(marks[highlight]) === side) {
      const arrival = el('span','arrival','待收 '+(highlight+1)+' · '+Array.from(d.source)[highlight]);
      head.append(arrival);
    }
    const body = el('div','poem');
    let ordinal = 0;
    if(!entries.length) body.append(el('span','small','等一个字。'));
    else for(const row of shownRows(entries,side)) {
      if(!row.length) continue;
      const p = el('p');
      if(free()) for (const {text,index} of row) {
        const b = el('button','freechar',text);
        b.dataset.index = String(index);
        b.dataset.ordinal = String(++ordinal);
        b.setAttribute('aria-label','在第 '+(index+1)+' 位「'+text+'」后'+(cuts.has(index)?'接回':'断行'));
        b.onclick = () => {
          remember(); const joined=cuts.delete(index);
          if(!joined) cuts.add(index);
          edit('第 '+(index+1)+' 位字后已'+(joined?'接回。':'断行。'));
          document.querySelector('.freechar[data-index="'+index+'"]').focus({preventScroll:true});
        };
        p.append(b);
      } else for (const ch of row) {
        const span = el('span','',ch.text);
        span.dataset.ordinal = String(++ordinal);
        p.append(span);
      }
      body.append(p);
    }
    const clue = el('div','paperclue');
    clue.append(el('span','small',free()?'自由断行':'题签 · □ 每格一字'));
    if(free()) clue.append(el('p','','点上方笺中字断行或接回。'));
    else (side ? face().pb : face().pa).forEach(line => clue.append(el('p','',line)));
    card.append(head,body,clue);$('twins').append(card);
  });
  $('undo').disabled = !history.length;
  $('hint').hidden = free();
  $('check').textContent = free()?'合印双笺':'核对双笺';
  $('proof').hidden = !sealed;
  if(sealed) {
    const exact = !free() && both.every((s,i)=>sideText(s)===(i?face().b:face().a).join(''));
    $('afterword').textContent = free() ? '这份读法由你落笔。两笺的每个字，都能在原稿里找到原位。' :
      exact ? face().note : '两封信都满足题签。你找到了另一种文字读法。';
    const index = E.addressIndex(d.source,sideText(both[0]),sideText(both[1]));
    const own = index.rank(marks);
    edition = { index, own, ordinal:own, marks:marks.slice() };
    $('play').max=String(marks.length);
    showEdition(own);
  } else edition = null;
}
function showEdition(ordinal) {
  edition.ordinal = ordinal;
  edition.marks = edition.index.at(ordinal);
  const multiple = edition.index.count > 1n;
  document.querySelector('.editions').hidden = !multiple;
  $('ordinal').value = String(ordinal);
  $('mine').disabled = ordinal === edition.own;
  $('editionCount').textContent = '这两封文字共有 '+edition.index.count+' 种配字。你的稿是第 '+edition.own+' 稿。';
  const differences = edition.marks.flatMap((red,i) =>
    red === marks[i] ? [] : [(i+1)+'→'+(red?'朱':'青')]);
  $('editionStatus').textContent = differences.length
    ? '复演与下载采用第 '+ordinal+' 稿。与原选法相异的字位：'+differences.join('、')+'。'
    : '复演与下载采用你的配字。';
  trace();
}
$('editionForm').onsubmit=event=>{
  event.preventDefault();
  const value=$('ordinal').value.trim();
  if(!/^[1-9][0-9]*$/.test(value) || BigInt(value)>edition.index.count){
    $('editionStatus').textContent='请输入 1 至 '+edition.index.count+' 之间的整数。仍在查看第 '+edition.ordinal+' 稿。';
    return;
  }
  showEdition(BigInt(value));
};
$('mine').onclick=()=>showEdition(edition.own);
function trace() {
  const selected=edition.marks, chars=Array.from(bookData().source);
  $('play').value=String(step);$('counter').textContent=step+' / '+marks.length;
  const box=$('trace');box.replaceChildren();
  chars.forEach((v,i)=>{
    const span=el('span',i<step?(selected[i]?'a':'b'):'future',v);
    if (i+1===step) span.classList.add('current');
    box.append(span);
  });
  document.querySelector('.poem .current')?.classList.remove('current');
  if(step===0){
    $('readingPosition').textContent='第 0 位 · 尚未读入双笺。'; return;
  }
  const red=selected[step-1];
  const ordinal=selected.slice(0,step).filter(x=>x===red).length;
  $('readingPosition').textContent='第 '+step+' 位「'+chars[step-1]+'」 → '+sideName(red?0:1)+'第 '+ordinal+' 字';
  document.querySelector((red?'.cardA':'.cardB')+' .poem [data-ordinal="'+ordinal+'"]').classList.add('current');
}
$('undo').onclick=()=>{
  if(!history.length)return;
  restore(history.pop());highlight=-1;$('status').textContent='已撤回上一步。';keep();render();
};
$('hint').onclick=()=>{
  const f=face(), ans=E.solve(bookData().source,f.pa.join(''),f.pb.join(''),marks);
  const index=ans.witness.findIndex((v,i)=>v!==marks[i]);
  if(index<0){$('status').textContent='两个题签都已吻合，点「核对双笺」可合印。';return;}
  highlight=index;
  $('status').textContent='提示：把第 '+(index+1)+' 位「'+Array.from(bookData().source)[index]+'」交给'+sideName(ans.witness[index]?0:1)+'。';
  render();
};
$('check').onclick=()=>{
  if(valid()){
    sealed=true;step=marks.length;highlight=-1;keep();render();
    $('status').textContent='双笺已合印。可复演每个字的位置，也可下载印样。';
    $('proof').scrollIntoView({block:'nearest',behavior:'instant'});return;
  }
  if(free()) $('status').textContent='一封笺还是空的。请分给它至少一个字位。';
  else {
    const issues = sides().flatMap((s,i)=>{
      const p = (i?face().pb:face().pa).join('');
      if(E.fits(sideText(s),p))return [];
      const first=Array.from(p).findIndex((c,j)=>c!=='□' && s[j] && s[j].text!==c);
      return [sideName(i)+(first<0?'':'第 '+(first+1)+' 字应为「'+Array.from(p)[first]+'」') +
        (s.length===Array.from(p).length?'':'（现 '+s.length+' / 需 '+Array.from(p).length+' 字）')];
    });
    $('status').textContent='还差一点：'+issues.join('，')+'。';
  }
};
$('again').onclick=()=>{remember();initial();edit('已回到起稿。可撤一步找回刚才的双笺。');$('original').children[0].focus();};
$('other').onclick=()=>{way=(way===0?1:0);$('route').value=String(way);loadBoard();$('route').focus();};
$('play').oninput=()=>{step=Number($('play').value);trace();};
$('prev').onclick=()=>{step=Math.max(0,step-1);trace();};
$('next').onclick=()=>{step=Math.min(marks.length,step+1);trace();};
$('help').onclick=()=>$('guide').showModal();
$('close').onclick=()=>$('guide').close();
books.forEach((b,i)=>$('letter').add(option(i,b.name)));
function routes(){
  $('route').replaceChildren();
  bookData().readings.forEach((r,i)=>$('route').add(option(i,r.name)));
  $('route').add(option(2,'自由落笔'));
}
$('letter').onchange=()=>{book=Number($('letter').value);way=0;routes();loadBoard();};
$('route').onchange=()=>{way=Number($('route').value);loadBoard();};
function exportProof() {
  const d=bookData(), both=E.read(d.source,edition.marks), w=760, y0=94, lineH=34;
  // Line breaks belong to ordinals within each poem; the new source addresses may differ.
  const rows = sides().map((s,i)=>shownRows(s,i).filter(r=>r.length)
    .flatMap(r=>{const lines=[];for(let p=0;p<r.length;p+=15)lines.push(r.slice(p,p+15));return lines;}));
  const poemsY=y0+Math.ceil(marks.length/17)*34+78;
  const h=poemsY+lineH*Math.max(...rows.map(r=>r.length))+42;
  const ns='http://www.w3.org/2000/svg', doc=document.implementation.createDocument(ns,'svg');
  const svg=doc.documentElement;
  function element(tag,attrs,parent=svg,value) {
    const n=doc.createElementNS(ns,tag);
    Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,String(v)));
    if(value!==undefined)n.textContent=value;parent.appendChild(n);return n;
  }
  svg.setAttribute('viewBox','0 0 '+w+' '+h);svg.setAttribute('width',w);svg.setAttribute('height',h);
  svg.setAttribute('data-edition',String(edition.ordinal));
  svg.setAttribute('data-edition-count',String(edition.index.count));
  element('title',{},svg,d.name+' · 第 '+edition.ordinal+' 稿 · 双层分色印样');
  element('desc',{},svg,'字的 data-index 从一计。两层共享原稿坐标，叠合即原信。');
  const colors=['#983c2b','#164940'];
  element('text',{x:28,y:46,'font-size':27,fill:'#263b32'},svg,'余字回信 ／ '+d.name);
  if(edition.index.count>1n) element('text',{x:520,y:46,'font-size':18,fill:'#263b32'},svg,'配字 '+edition.ordinal+' / '+edition.index.count);
  both.forEach((entries,side)=>{
    const group=element('g',{id:'layer-'+(side?'green':'red'),fill:colors[side],'font-family':'serif','font-size':24});
    entries.forEach(ch=>{
      const x=32+(ch.index%17)*41, y=y0+Math.floor(ch.index/17)*34;
      element('text',{x,y,'data-index':ch.index+1},group,ch.text);
      if(side===0)element('ellipse',{cx:x+12,cy:y-8,rx:17,ry:16,fill:'none',stroke:colors[side]},group);
      else element('path',{d:'M'+x+' '+(y+4)+'h24',stroke:colors[side]},group);
    });
    const x=30+side*365;
    element('text',{x,y:poemsY-38,'font-size':17},group,sideName(side));
    rows[side].forEach((r,i)=>element('text',{x,y:poemsY+i*lineH,'font-size':20},group,sideText(r)));
  });
  const url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(doc)],{type:'image/svg+xml'}));
  const a=document.createElement('a');a.href=url;a.download=d.name+'-'+(free()?'自由落笔':face().name)+(edition.index.count>1n?'-第'+edition.ordinal+'稿':'')+'-分色印样.svg';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1500);
}
$('save').onclick=exportProof;
routes();loadBoard();
