'use strict';
const $ = id => document.getElementById(id);
const original = {h:[2,1,3], v:[3,2,1], sheet:1, x:'1/2', y:'1/3', dx:1, dy:1};
const presets = {
  diagonal: original, horizontal: {...original, dy:0}, short: {...original, dy:0,sheet:3},
  corner: {...original,y:'1/2'}, torus: {...original,h:[1],v:[1],dx:2}
};
const edgeName = {R:'向右', L:'向左', U:'向上', D:'向下', vertex:'首触顶点', return:'回到起点'};
let result, selected = 0, sequence = 0;
const rational = s => {
  const [p,q=1] = s.split('/').map(Number);
  return p/q;
};
const at = ([x,y]) => [18+144*rational(x),165-144*rational(y)];
function readInputs() {
  const perm = id => $(id).value.trim().split(/[\s,，]+/).map(Number);
  return {h:perm('h'), v:perm('v'), sheet:Number($('sheet').value), x:$('x').value.trim(),
          y:$('y').value.trim(), dx:Number($('dx').value), dy:Number($('dy').value)};
}
function fill(d) {
  for (const k of Object.keys(original)) $(k).value = Array.isArray(d[k]) ? d[k].join(' ') : d[k];
}
function eventName(s) {
  if (s.edge === 'vertex') return '首触顶点 ' + result.vertex.corner;
  if (s.edge === 'return') return '回到方格 ' + s.sheet + ' 的起点';
  return edgeName[s.edge] + '穿边 → 方格 ' + s.next_sheet;
}
function tile(sheet) {
  const grid = [1,2,3,4,5].map(i => {
    const offset = i*24;
    return '<path d="M'+(18+offset)+' 21v144M18 '+(21+offset)+'h144"/>';
  }).join('');
  const line = (seg, current) => {
    const [x,y]=at(seg.from),[u,v]=at(seg.to);
    let decoration = '';
    const length=Math.hypot(u-x,v-y);
    if (current && length > 1e-8) {
      const ux=(u-x)/length, uy=(v-y)/length;
      const size=Math.min(7,length*.36), wide=size*.55;
      const tx=x+(u-x)*.72, ty=y+(v-y)*.72;
      const points=[[tx,ty],[tx-size*ux-wide*uy,ty-size*uy+wide*ux],
                    [tx-size*ux+wide*uy,ty-size*uy-wide*ux]];
      decoration='<polygon points="'+points.map(p=>p.join(',')).join(' ')+'" fill="#a83c28"/>'+
        '<circle cx="'+x+'" cy="'+y+'" r="3.1" fill="#fcfbf4" stroke="#a83c28" stroke-width="1.7"/>'+
        '<circle cx="'+u+'" cy="'+v+'" r="2.7" fill="#a83c28"/>';
    }
    return '<path d="M'+x+' '+y+'L'+u+' '+v+'" stroke="'+(current?'#a83c28':'#73979a')+
      '" stroke-width="'+(current?3:1.5)+'" fill="none"/>'+decoration;
  };
  const s=result.segments[selected];
  const active=s.sheet===sheet;
  const lines=result.segments.filter(r=>r.sheet===sheet).map(r=>line(r,false)).join('');
  const next=result.segments[selected+1];
  let arrival='';
  if(next && next.sheet===sheet) {
    const [x,y]=at(next.from);
    arrival='<circle class="arrival" cx="'+x+'" cy="'+y+'" r="4.7" fill="#f6f7ed" stroke="#126d75" stroke-width="2.1"/>';
  }
  const label = '方格 '+String(sheet).padStart(2,'0');
  return '<div class="tile"><svg role="img" aria-label="'+label+(active?' 当前航段':' 全程轨迹')+
    '" viewBox="0 0 180 180"><rect x="18" y="21" width="144" height="144" fill="#f6f7ed"/>'+
    '<g fill="none" stroke="#d4dfd4" stroke-width=".85">'+grid+'</g>'+
    '<path d="M18 21h144v144H18z" fill="none" stroke="'+(active?'#233f44':'#97aaa1')+
    '" stroke-width="'+(active?'1.9':'1.1')+'"/>' +lines+(active?line(s,true):'')+arrival+
    '<g fill="#536c66" font-family="monospace" font-size="10"><text x="10" y="176">0</text>'+
    '<text x="159" y="176">1</text><text x="6" y="26">1</text></g></svg>'+
    '<div class="tile-label '+(active?'hot':'')+'">'+label+'</div></div>';
}
function go(index) {
  if (!result) return;
  const segments=result.segments;
  selected=Math.max(0,Math.min(index,segments.length-1));
  const s=segments[selected];
  $('tiles').innerHTML=result.input.h.map((_,i)=>tile(i+1)).join('');
  $('step-count').textContent=(selected+1)+' / '+segments.length;
  $('step-line').textContent='方格 '+s.sheet+' · '+eventName(s);
  $('step-coord').textContent='t = '+s.t0+' → '+s.t1+'   ('+s.to.join(', ')+')';
  $('prev').disabled=selected===0;
  $('next').disabled=selected===segments.length-1;
  $('rows').querySelector('.active')?.classList.remove('active');
  $('rows').children[selected].classList.add('active');
}
function present(d) {
  result=d;
  $('chart-count').textContent=d.input.h.length+' 张方格 · '+d.components.length+' 个分量';
  $('time').textContent=d.time;
  $('kind').textContent=d.kind==='return'?'首返时间':'顶点首触时间';
  if (d.kind==='return') {
    $('why').innerHTML='<b>t = '+d.time+'，回到方格 '+d.input.sheet+' 的 ('+d.input.x+', '+d.input.y+')</b>'+[...d.orbit,d.orbit[0]].join(' → ')+
      '。每过 '+d.base_period+' 时间单位，基环面坐标重复一次。';
  } else {
    $('why').innerHTML='<b>方格 '+d.vertex.sheet+' 的 '+d.vertex.corner+' 角</b>横、纵两边同时到达。归入顶点类 V'+d.vertex.class+'，航线在这里结束。';
  }
  $('rows').innerHTML=d.segments.map((s,i)=>'<tr><td><button type="button" data-index="'+i+
    '" aria-label="回看第 '+(i+1)+' 段">'+(i+1)+'</button></td><td>'+s.sheet+'</td><td>'+s.t1+
    '</td><td>('+s.to.join(', ')+')</td><td>'+eventName(s)+'</td></tr>').join('');
  $('proof').innerHTML='<p>本原方向 ('+d.primitive.join(', ')+')；'+
    (d.kind==='return'?'单回合穿边词':'首触前已穿的边')+' <code>'+ (d.word.join(' ')||'∅')+'</code>。</p>'+
    (d.unit_permutation?'<p>将该词依次作用于各方格，得到像列 ['+d.unit_permutation.join(', ')+']。</p>':'')+
    d.components.map((c,i)=>'<p><b>分量 '+(i+1)+'</b>　方格 '+c.sheets.join('、')+'；顶点数 '+
      c.vertices.length+'，χ = '+c.chi+'，亏格 '+c.genus+'。交换子循环 '+
      c.commutator_cycles.map(s=>'('+s.join(' ')+')').join(' ')+'。</p>').join('')+
    d.vertices.map(v=>'<p class="vertices">V'+v.id+' · 锥角 '+(2*v.angle_turns)+'π　'+v.corners.join('，')+'</p>').join('');
  go(0);
}
async function launch(d, loadForm=false) {
  const thisRun=++sequence;
  try {
    const response=await fetch('flight',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
    const payload=await response.json();
    if (thisRun!==sequence) return;
    if (!response.ok) throw new Error(payload.error);
    if (loadForm) fill(d);
    $('error').textContent='';
    present(payload);
  } catch(err) {
    if (thisRun===sequence) $('error').textContent='发射失败。'+err.message;
  }
}
$('form').addEventListener('submit',e=>{e.preventDefault();launch(readInputs());});
$('form').addEventListener('input',()=>{sequence++;$('preset').value='custom';$('error').textContent='设定已修改，发射后更新航线图。';});
$('preset').addEventListener('change',()=>{const d=presets[$('preset').value];if(d){fill(d);launch(d);}});
$('prev').addEventListener('click',()=>go(selected-1));
$('next').addEventListener('click',()=>go(selected+1));
$('rows').addEventListener('click',e=>{
  const row=e.target.closest('tr');
  if(!row) return;
  go(Number(row.querySelector('button').dataset.index));
  const chart=document.querySelector('.chart');
  const bounds=chart.getBoundingClientRect();
  if(bounds.top<0 || bounds.bottom>innerHeight) {
    chart.scrollIntoView({behavior:'instant',block:'center'});
  }
  $('step-count').focus({preventScroll:true});
});
$('save').addEventListener('click',()=>{
  if(!result) return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='voyage-certificate.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
});
$('open').addEventListener('click',()=>$('upload').click());
$('upload').addEventListener('change',async()=>{
  const file=$('upload').files[0];
  if(!file) return;
  try {
    if(file.size>2_000_000) throw new Error('文件超过 2 MB。');
    const d=JSON.parse(await file.text());
    $('preset').value='custom';
    await launch(d?.input??d,true);
  } catch(err) { $('error').textContent='无法打开文件。'+err.message; }
  $('upload').value='';
});
if (!document.getElementById('study-data')) launch(original);
