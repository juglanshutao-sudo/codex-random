'use strict';
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
const font="LetterSC, 'Noto Sans CJK SC', sans-serif",ctx=document.createElement('canvas').getContext('2d');
let doc=sample(),active='D01',currentPanel='P1',reading=false,step=0,tool=null,drag=null,issues=[];
const msg=t=>{$('status').textContent=t};
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const selected=()=>doc.lines.find(b=>b.id===active);
const panel=()=>doc.panels.find(p=>p.id===currentPanel);
const key=b=>b.panel+'-'+b.speaker;
const tip=b=>({x:doc.anchors[key(b)].x+b.dx,y:doc.anchors[key(b)].y+b.dy});
const measure=(text,size)=>{ctx.font=size+'px '+font;return ctx.measureText(text).width};
const box=b=>Letter.layout(b,measure);
const pt=p=>p.x+','+p.y;
function readingOrder(){
  const bands=[];
  for(const p of [...doc.panels].sort((a,b)=>a.y-b.y||a.x-b.x)){
    const row=bands.find(r=>p.y<r[0].y+Math.min(p.h,r[0].h)*.45);
    if(row)row.push(p);else bands.push([p]);
  }
  return bands.flatMap(row=>row.sort((a,b)=>doc.direction==='ltr'?a.x-b.x:b.x-a.x).flatMap(p=>doc.lines.filter(b=>b.panel===p.id)));
}
function review(){
  const out=[];
  function add(kind,b,msg,related=''){out.push({kind,id:b.id,msg,token:[kind,b.id,related].join('/')})}
  for(const b of doc.lines){
    if(box(b).overflow)add('溢出',b,'文字超出可排范围。增加宽度或高度，或减小字号。');
    for(const z of doc.zones)if(Letter.covers(b,z))add('遮挡',b,'气泡盖住「'+z.name+'」。',z.id);
    const p=doc.panels.find(p=>p.id===b.panel);
    if(b.x-b.w/2<p.x||b.x+b.w/2>p.x+p.w||b.y-b.h/2<p.y||b.y+b.h/2>p.y+p.h)add('跨格',b,'气泡轮廓越过所属分格边界。');
  }
  // An opaque balloon can erase an earlier line in export order. Measure
  // the actual shaped text on each baseline, including its ink ascenders.
  const stack=readingOrder();
  for(const [i,b] of stack.entries()){
    const ink=box(b).rows.filter(r=>r.text).map(r=>{
      ctx.font=b.size+'px '+font;
      ctx.textAlign='center';
      const m=ctx.measureText(r.text);
      const baseline=b.y+r.dy+b.size*.34;
      return {x:b.x-m.actualBoundingBoxLeft,y:baseline-m.actualBoundingBoxAscent,
        w:m.actualBoundingBoxLeft+m.actualBoundingBoxRight,h:m.actualBoundingBoxAscent+m.actualBoundingBoxDescent};
    });
    for(const cover of stack.slice(i+1)){
      if(ink.some(r=>r.w>0 && r.h>0 && Letter.covers(cover,r)))
        add('遮字',b,cover.id+' 的气泡覆盖 '+b.id+' 的文字范围。请移动气泡，或核对后保留。',cover.id);
    }
  }
  doc.lines.forEach((b,i)=>{
    for(const c of doc.lines.slice(i+1)){
      if(Letter.crosses(Letter.tail(b,tip(b)),Letter.tail(c,tip(c))))add('穿尾',b,'尾线与 '+c.id+' 交叉。',c.id);
    }
    const a=doc.lines.slice(0,i).reverse().find(v=>v.panel===b.panel);
    if(a && (b.y<a.y-Math.min(a.h,b.h)*.55 || (Math.abs(b.y-a.y)<Math.min(a.h,b.h)*.48 && (doc.direction==='ltr'?b.x<a.x:b.x>a.x))))add('读序',b,'与前句 '+a.id+' 的位置读向有歧义。',a.id);
  });
  return out;
}
function balloon(b, editing=false){
  const t=Letter.tail(b,tip(b)),d=box(b);
  const outline=t?'M'+pt(t.right)+' A'+b.w/2+' '+b.h/2+' 0 1 1 '+pt(t.left)+' L'+pt(t.a)+' Z':'';
  const body=t?'<path d="'+outline+'"/>':'<ellipse cx="'+b.x+'" cy="'+b.y+'" rx="'+b.w/2+'" ry="'+b.h/2+'"/>';
  const attr=editing?'class="bubble" data-balloon="'+esc(b.id)+'" role="button" aria-label="'+esc(b.id+' '+b.speaker+' '+b.text)+'"':'';
  return '<g id="'+esc(b.id)+'" data-source="'+esc(b.text)+'" data-speaker="'+esc(b.speaker)+'" data-panel="'+esc(b.panel)+'" '+attr+'><g fill="#fffdf2" stroke="#273830" stroke-width="2.5" stroke-linejoin="round">'+body+'</g><text xml:space="preserve" fill="#1e302b" text-anchor="middle" font-family="'+font+'" font-size="'+b.size+'">'+d.rows.map(r=>'<tspan x="'+b.x+'" y="'+(b.y+r.dy+b.size*.34)+'">'+esc(r.text)+'</tspan>').join('')+'</text></g>';
}
function paint(){
  const svg=$('page'),s=selected(),all=readingOrder();
  svg.setAttribute('viewBox','0 0 '+doc.width+' '+doc.height);svg.style.aspectRatio=doc.width+'/'+doc.height;
  const visible=reading?all.slice(0,step+1):all;
  let content='<image href="'+esc(doc.image)+'" width="'+doc.width+'" height="'+doc.height+'" preserveAspectRatio="none"/>';
  if(reading){
    const seen=new Set(visible.map(b=>b.panel));
    content+=doc.panels.filter(p=>!seen.has(p.id)).map(p=>'<rect x="'+p.x+'" y="'+p.y+'" width="'+p.w+'" height="'+p.h+'" fill="#21372f" opacity=".73"/>').join('');
  }else if($('guides').checked){
    content+=doc.panels.map(p=>'<rect x="'+p.x+'" y="'+p.y+'" width="'+p.w+'" height="'+p.h+'" fill="none" stroke="#476a84" stroke-width="2" stroke-dasharray="7 5"/>').join('');
    content+=doc.zones.map(z=>'<rect x="'+z.x+'" y="'+z.y+'" width="'+z.w+'" height="'+z.h+'" fill="#db6528" fill-opacity=".22" stroke="#aa4b20" stroke-width="2.3" stroke-dasharray="5 3"><title>'+esc(z.name)+'</title></rect>').join('');
    content+=Object.entries(doc.anchors).map(([k,a])=>'<path d="M'+(a.x-6)+' '+a.y+'h12m-6 -6v12" stroke="#da481a" stroke-width="2.5"><title>'+esc(k)+'</title></path>').join('');
  }
  content+=visible.map(b=>balloon(b,!reading)).join('');
  if(!reading && s && !tool){
    const a=tip(s),x=s.x-s.w/2-4,y=s.y-s.h/2-4;
    content+='<rect pointer-events="none" x="'+x+'" y="'+y+'" width="'+(s.w+8)+'" height="'+(s.h+8)+'" rx="7" fill="none" stroke="#386937" stroke-width="2" stroke-dasharray="6 4"/><circle class="handle" data-tip="yes" cx="'+a.x+'" cy="'+a.y+'" r="7" fill="#c6ee8f" stroke="#2c522f" stroke-width="2"><title>调整尾尖</title></circle>';
  }
  if(drag?.mark){const a=drag.start,b=drag.end;content+='<rect x="'+Math.min(a.x,b.x)+'" y="'+Math.min(a.y,b.y)+'" width="'+Math.abs(b.x-a.x)+'" height="'+Math.abs(b.y-a.y)+'" stroke="#a64b20" fill="#d76d33" fill-opacity=".2"/>'}
  svg.innerHTML=content;
}
function render(full=true){
  issues=review(); const s=selected(),order=readingOrder(),i=s?order.indexOf(s):-1;
  $('title').textContent=doc.title;$('counts').textContent=doc.panels.length+' 格  /  '+doc.lines.length+' 句  ·  '+doc.width+' × '+doc.height;
  $('position').textContent=String(i+1).padStart(2,'0')+' / '+doc.lines.length;
  $('direction').value=doc.direction;$('edit').setAttribute('aria-pressed',!reading);$('preview').setAttribute('aria-pressed',reading);
  $('steps').hidden=!reading;$('counter').textContent=(step+1)+' / '+order.length;
  $('prev').disabled=step<=0;$('next').disabled=step>=order.length-1;
  $('hint').hidden=reading;$('hint').textContent=tool?tool.hint:'拖动气泡落位，拖动圆点调整尾尖。';
  $('issueCount').textContent=issues.filter(w=>!doc.waivers.includes(w.token)).length;
  $('panels').innerHTML=doc.panels.map((p,n)=>'<button data-panel="'+esc(p.id)+'" aria-pressed="'+(p.id===currentPanel)+'">格 '+String(n+1).padStart(2,'0')+'</button>').join('');
  const group=doc.lines.filter(b=>b.panel===currentPanel);
  $('script').innerHTML=group.map(b=>'<button data-line="'+esc(b.id)+'" class="lineItem '+(s===b?'active':'')+'"><span class="serial">'+String(order.indexOf(b)+1).padStart(2,'0')+'</span><span><strong>'+esc(b.speaker)+'</strong><span class="excerpt">'+esc(b.text)+'</span></span></button>').join('')||'<p style="padding:0 12px">本格暂无对白。请打开台本添加。</p>';
  document.querySelector('.inspector').hidden=!s||reading;$('ident').textContent=s?s.id:'';
  if(s){
    if(full)$('copy').value=s.text;
    $('width').min=24;$('width').max=Math.max(24,doc.width);$('width').value=s.w;$('size').value=s.size;
    $('widthOut').textContent=s.w+' px';$('sizeOut').textContent=s.size+' px';
    if(full)$('numbers').innerHTML='<div class="numeric">'+[['x','中心 X'],['y','中心 Y'],['h','高度'],['dx','尾尖 ΔX'],['dy','尾尖 ΔY']].map(([k,l])=>'<label>'+l+'<input type="number" step="1" data-num="'+k+'" value="'+Math.round(s[k])+'"></label>').join('')+'</div>';
    $('up').disabled=group.indexOf(s)<=0;$('down').disabled=group.indexOf(s)===group.length-1;
  }
  document.body.classList.toggle('marking',Boolean(tool));paint();
}
function focusBalloon(b){
  const holder=document.querySelector('.drawing');
  if(!b || Number($('zoom').value)<=1)return;
  const at=new DOMPoint(b.x,b.y).matrixTransform($('page').getScreenCTM());
  const bounds=holder.getBoundingClientRect();
  holder.scrollLeft+=at.x-bounds.left-holder.clientWidth/2;
  holder.scrollTop+=at.y-bounds.top-holder.clientHeight/2;
}
function choose(b,follow=true){
  active=b?.id||'';
  if(b)currentPanel=b.panel;
  if(reading&&b)step=readingOrder().indexOf(b);
  render();
  if(follow)focusBalloon(b);
}
$('panels').onclick=e=>{const v=e.target.closest('[data-panel]');if(v){currentPanel=v.dataset.panel;choose(doc.lines.find(b=>b.panel===currentPanel))}};
$('script').onclick=e=>{const v=e.target.closest('[data-line]');if(v)choose(doc.lines.find(b=>b.id===v.dataset.line))};
$('guides').oninput=paint;
$('zoom').onchange=()=>{
  const holder=document.querySelector('.drawing'),z=Number($('zoom').value);
  holder.classList.toggle('zoomed',z>1);holder.style.setProperty('--zoom',z);
  focusBalloon(selected());
};

$('direction').onchange=e=>{doc.direction=e.target.value;if(reading)choose(readingOrder()[0]);else render()};
$('preview').onclick=()=>{reading=true;tool=null;choose(readingOrder()[0]);msg('按台本顺序预读。格内有歧义时可在调校区调整顺序。')};
$('edit').onclick=()=>{reading=false;tool=null;render();msg('')};
$('next').onclick=()=>choose(readingOrder()[Math.min(step+1,doc.lines.length-1)]);
$('prev').onclick=()=>choose(readingOrder()[Math.max(0,step-1)]);
$('copy').oninput=e=>{selected().text=e.target.value;render(false)};
for(const [id,prop] of [['width','w'],['size','size']])$(id).oninput=e=>{selected()[prop]=+e.target.value;render(false)};
$('numbers').onchange=e=>{const k=e.target.dataset.num,v=e.target.valueAsNumber;if(!k||!Number.isFinite(v))return render();const b=selected(),a=doc.anchors[key(b)];const limits={x:[0,doc.width],y:[0,doc.height],h:[24,doc.height],dx:[-a.x,doc.width-a.x],dy:[-a.y,doc.height-a.y]};b[k]=clamp(v,...limits[k]);render()};
$('retie').onclick=()=>{selected().dx=selected().dy=0;render();msg('尾尖已回到当前角色锚点。')};
for(const [id,n] of [['up',-1],['down',1]])$(id).onclick=()=>{const b=selected(),g=doc.lines.filter(l=>l.panel===b.panel),other=g[g.indexOf(b)+n];if(!other)return;const a=doc.lines.indexOf(b),k=doc.lines.indexOf(other);[doc.lines[a],doc.lines[k]]=[doc.lines[k],doc.lines[a]];render()};
function pointer(e){const p=new DOMPoint(e.clientX,e.clientY).matrixTransform($('page').getScreenCTM().inverse());return {x:Math.round(clamp(p.x,0,doc.width)),y:Math.round(clamp(p.y,0,doc.height))}}
$('page').onpointerdown=e=>{
  if(reading||e.button!==0)return;const pos=pointer(e);
  if(tool){drag={mark:true,start:pos,end:pos}}
  else{const hit=e.target.closest('[data-balloon],[data-tip]');if(!hit)return;
    if(hit.dataset.balloon)choose(doc.lines.find(b=>b.id===hit.dataset.balloon),false);
    const b=selected(),isTip=!!hit.dataset.tip;drag={start:pos,origin:isTip?tip(b):{x:b.x,y:b.y},isTip};
  }
  $('page').setPointerCapture(e.pointerId);e.preventDefault();
};
$('page').onpointermove=e=>{if(!drag)return;const pos=pointer(e);
  if(drag.mark){drag.end=pos;paint();return}
  const b=selected(),x=clamp(drag.origin.x+pos.x-drag.start.x,0,doc.width),y=clamp(drag.origin.y+pos.y-drag.start.y,0,doc.height);
  if(drag.isTip){const a=doc.anchors[key(b)];b.dx=x-a.x;b.dy=y-a.y}else{b.x=x;b.y=y}paint();
};
$('page').onpointerup=e=>{if(!drag)return;const d=drag;drag=null;if(d.mark)finishMark(d.start,pointer(e));else render()};
$('page').onpointercancel=()=>{drag=null;render()};
window.addEventListener('keydown',e=>{if(e.key==='Escape'&&tool){tool=null;drag=null;render();msg('已取消标注。')}});
function sheet(title,html){$('sheet').onclick=null;$('sheet').innerHTML='<h2>'+title+'</h2>'+html;if(!$('modal').open)$('modal').showModal()}
function startTool(type,name){
  if(type==='panel'&&doc.panels.length>=40||type==='zone'&&doc.zones.length>=120){msg('此页已达到分格或保护区上限。');$('modal').close();return}
  tool={type,name,hint:type==='anchor'?'点选说话者位置。Esc 取消。':'拖出矩形范围。Esc 取消。'};drag=null;reading=false;$('guides').checked=true;$('modal').close();render();msg(tool.hint)}
function fresh(prefix,items){let n=1;while(items.some(x=>x.id===prefix+n))n++;return prefix+n}
function finishMark(a,b){
  const t=tool;if(!t)return;
  if(t.type==='anchor'){const s=selected();doc.anchors[key(s)]=b;for(const l of doc.lines.filter(l=>key(l)===key(s))){l.dx=clamp(l.dx,-b.x,doc.width-b.x);l.dy=clamp(l.dy,-b.y,doc.height-b.y)}}
  else{const rect={x:Math.min(a.x,b.x),y:Math.min(a.y,b.y),w:Math.abs(a.x-b.x),h:Math.abs(a.y-b.y)};
    if(Math.min(rect.w,rect.h)<8){msg('范围过小。请拖出至少 8 × 8 像素的区域。');return paint()}
    if(t.type==='zone')doc.zones.push({...rect,id:fresh('Z',doc.zones),panel:currentPanel,name:t.name});
    if(t.type==='resizePanel')Object.assign(panel(),rect);
    if(t.type==='panel'){const id=fresh('P',doc.panels);doc.panels.push({...rect,id,name:t.name||id});currentPanel=id;active=''}
  }tool=null;render();msg('标注已更新。')
}
$('mark').onclick=()=>{
  sheet('分格与标注','<p>当前分格 '+esc(currentPanel)+' · '+esc(panel().name)+'</p><label>新标注名称<input id="markName" type="text" maxlength="60" value="保护区"></label><div class="row"><button id="addzone">画保护区</button><button id="addpanel">画新分格</button><button id="resizepanel">重画本格</button></div><p>角色锚点连接同格同名角色的各句尾尖。</p><button id="anchor" '+(!selected()?'disabled':'')+'>标出 '+esc(selected()?.speaker||'角色')+' 的锚点</button><h3>本格保护区</h3>'+doc.zones.filter(z=>z.panel===currentPanel).map(z=>'<p>'+esc(z.name)+' <button data-remove="'+esc(z.id)+'">移除</button></p>').join(''));
  $('addzone').onclick=()=>startTool('zone',$('markName').value.trim()||'保护区');$('addpanel').onclick=()=>startTool('panel',$('markName').value.trim());$('resizepanel').onclick=()=>startTool('resizePanel');$('anchor').onclick=()=>startTool('anchor');
  $('sheet').onclick=e=>{if(e.target.dataset.remove){doc.zones=doc.zones.filter(z=>z.id!==e.target.dataset.remove);render();$('mark').click()}}
};
$('review').onclick=()=>{
  sheet('落位检查',issues.length?issues.map((w,n)=>'<div class="warnRow"><strong>'+esc(w.kind+' · '+w.id)+'</strong><p>'+esc(w.msg)+'</p><button data-locate="'+n+'">定位对白</button>'+(w.kind==='溢出'?'':'<button data-waive="'+n+'">'+(doc.waivers.includes(w.token)?'恢复提示':'保留此安排')+'</button>')+'</div>').join(''):'<p>当前页通过尾线、保护区、气泡边界、对白互遮、排字容量与同格读向检查。</p>');
  $('sheet').onclick=e=>{if(e.target.hasAttribute('data-locate')){const w=issues[+e.target.dataset.locate];reading=false;$('guides').checked=true;choose(doc.lines.find(l=>l.id===w.id));$('modal').close();msg(w.msg)}
    if(e.target.hasAttribute('data-waive')){const k=issues[+e.target.dataset.waive].token;doc.waivers=doc.waivers.includes(k)?doc.waivers.filter(x=>x!==k):[...doc.waivers,k];render();$('review').click()}}
};
