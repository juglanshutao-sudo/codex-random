"use strict";
const E=Bud, $=id=>document.getElementById(id), storeKey='sprouts.folio.1';
const makeBook=id=>({format:'bud-1',n:PUZZLES[id].n,moves:structuredClone(PUZZLES[id].moves)});
let book=makeBook('divide'), puzzle='divide', cursor=book.moves.length, face=0, points=[],mask=0, snapshots;
try {
  const saved=JSON.parse(localStorage.getItem(storeKey));
  if(saved){E.replay(saved.book);book=saved.book;cursor=Math.max(0,Math.min(book.moves.length,Number.isInteger(saved.cursor)?saved.cursor:book.moves.length));
    puzzle=Object.hasOwn(PUZZLES,saved.puzzle)?saved.puzzle:null;face=Number.isInteger(saved.face)?saved.face:0;}
}catch{}
function save(){try{localStorage.setItem(storeKey,JSON.stringify({book,cursor,puzzle,face}));}catch{$('status').textContent='浏览器无法保存，可用交换棋谱手动留存。';}}
const current=()=>snapshots[cursor], label=p=>p ? E.name(current().faces[face][p[0]][p[1]])+'·'+(p[1]+1) : '待选';
const faceName=Ink.faceName, player=i=>i%2?'乙':'甲';
const eq=(p,q)=>p&&q&&p[0]===q[0]&&p[1]===q[1];
function message(t){$('status').textContent=t;}
function updateState(preferred){
  snapshots=E.replay(book);const s=current();
  face=(preferred>=0 && preferred<s.faces.length)?preferred:Math.max(0,s.faces.findIndex((_,i)=>E.viable(s,i)));
  points=[];mask=0;render();save();
}
function selectedMove(){const [a,b]=points.slice().sort((p,q)=>p[0]-q[0]||p[1]-q[1]);return {f:face,a,b,mask};}
function viableEnd(p){
 const s=current(),id=s.faces[face][p[0]][p[1]];
 if(s.degree[id]>=3)return false;
 if(!points.length)return E.viable(s,face);
 return s.faces[face][points[0][0]][points[0][1]]!==id||s.degree[id]<=1;
}
function choose(p){if(points.length===2){points=[];mask=0;}if(!viableEnd(p))return;points.push(p);mask=0;message('');render(true);}
function memberNames(r){return [...new Set(r)].map(E.name).join('·');}
function redrawDiagram(){
  const s=current(),rings=s.faces[face],mobile=matchMedia('(max-width:760px)').matches;
  const width=mobile?Math.min(700,Math.max(340,$('paper').clientWidth)):760;
  const big=rings.map((r,i)=>({r,i})).filter(o=>o.r.length>1), singles=rings.map((r,i)=>({r,i})).filter(o=>o.r.length===1);
  const annotation=points.length===2?Ink.describe(s,selectedMove()):null;
  const boxes=[];let y=0;
  if(big.length===1&&singles.length===1){
    const h=mobile?217:264;boxes[big[0].i]=[width*.35,h*.53,width*.245,h*.31];
    boxes[singles[0].i]=[width*.81,h*.53,0,0];y=h;
  } else{
    const cols=mobile?1:Math.min(2,big.length);
    big.forEach((o,idx)=>{const row=Math.floor(idx/cols),bw=width/cols,ht=mobile?202:218;
      boxes[o.i]=[(idx%cols+.5)*bw,(row+.5)*ht,bw*.36,ht*.33];y=Math.max(y,(row+1)*ht);});
    if(singles.length){
      const cols=Math.min(mobile?3:4,singles.length),h=big.length?100:(mobile?165:238);
      singles.forEach((o,idx)=>{boxes[o.i]=[(idx%cols+.5)*width/cols,y+(Math.floor(idx/cols)+.5)*h,0,0];});
      y+=Math.ceil(singles.length/cols)*h;
    }
  }
  let scene='<defs><pattern id="section" patternUnits="userSpaceOnUse" width="8" height="8" patternTransform="rotate(32)"><path d="M0 0V8" stroke="#a9c397" stroke-width=".65" opacity=".35"/></pattern></defs>';
  for(const [i,r] of rings.entries()){
    const [x,cy,rx,ry]=boxes[i],solo=r.length===1,n=r.length;
    const allocation=annotation?.split && annotation.allocations.find(a=>a.index===i);
    const dest=allocation?faceName(allocation.dest):'';
    let coords=[];
    if(solo)coords=[[x,cy]];
    else{
      const at=t=>{const a=2*Math.PI*t-.48;return [x+rx*Math.cos(a)*(1+.065*Math.sin(3*a)),cy+ry*Math.sin(a)*(1+.12*Math.cos(2*a))-.12*ry*Math.cos(a)]};
      coords=r.map((_,j)=>at(j/n));let d='';for(let z=0;z<=120;z++)d+=(z?'L':'M')+at(z/120).map(v=>v.toFixed(2)).join(' ');d+='Z';
      scene+='<path d="'+d+'" fill="url(#section)" stroke="#b7c79b" stroke-width="2.4"/>';
      scene+='<text x="'+x+'" y="'+(cy+5)+'" fill="#c0cead" font-size="'+(mobile?10:13)+'" text-anchor="middle" font-family="monospace">'+(dest?('圈 '+(i+1)+' → '+dest):'边界 '+(i+1))+'</text>';
    }
    if(solo)scene+='<circle cx="'+x+'" cy="'+cy+'" r="29" fill="none" stroke="#a4b797" stroke-dasharray="2 6"/><text x="'+x+'" y="'+(cy+47)+'" fill="#c0cead" font-size="12" text-anchor="middle">'+(dest?'孤芽 → '+dest:'孤芽')+'</text>';
    r.forEach((v,j)=>{
      const [cx,py]=coords[j],p=[i,j],live=s.degree[v]<3,selected=points.some(q=>eq(p,q));
      const can=points.length===2?live&&E.viable(s,face):viableEnd(p),rad=(n>11&&mobile)?10:13;
      const label=E.name(v),short=label+(solo?'':'·'+(j+1));
      scene+='<g class="'+(can?'corner':'')+'" transform="translate('+cx.toFixed(2)+' '+py.toFixed(2)+')"'+(can?' role="button" tabindex="0" data-c="'+i+'" data-i="'+j+'" aria-label="选 '+label+'，边界 '+(i+1)+'，位置 '+(j+1)+'，余命 '+(3-s.degree[v])+'"':'')+'><title>'+label+' · 位置 '+(j+1)+' · 余命 '+(3-s.degree[v])+'</title><circle r="'+(mobile?20:22)+'" fill="transparent"/>';
      scene+='<circle class="focus" r="'+(rad+4)+'" fill="none" stroke="'+(selected?'#fff0b0':'none')+'" stroke-width="2"/><circle r="'+rad+'" fill="'+(selected?'#fff1bf':can?'#edb58c':'#456757')+'" stroke="'+(can||selected?'#172f24':'#879b87')+'" stroke-width="1.2"/>';
      scene+='<text y="4.5" font-family="Georgia,serif" font-size="'+(short.length>1?11:15)+'" font-weight="bold" fill="'+(can||selected?'#213f31':'#dce3cf')+'" text-anchor="middle">'+short+'</text>';
      if(live)for(let k=0;k<3-s.degree[v];k++)scene+='<circle cx="'+((k-(2-s.degree[v])/2)*5)+'" cy="'+(-rad-5)+'" r="1.9" fill="#e8be83"/>';
      scene+='</g>';
    });
  }
  $('paper').innerHTML='<svg class="map" viewBox="0 0 '+width+' '+y+'" aria-label="边界走向和孤立芽">'+scene+'</svg>';
  $('paper').querySelectorAll('[data-c]').forEach(el=>{
    const select=()=>{const p=[+el.dataset.c,+el.dataset.i];choose(p);
      const target=$('paper').querySelector('[data-c="'+p[0]+'"][data-i="'+p[1]+'"]')||$('paper').querySelector('[data-c]');
      target?.focus({preventScroll:true});};
    el.onclick=select;el.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select();}};
  });
}
function render(){
 const s=current(),ended=!s.faces.some((_,i)=>E.viable(s,i));
 $('boardTitle').textContent=faceName(face)+' · 边界展开';
 $('faceNav').innerHTML='<select aria-label="切换面">'+s.faces.map((_,i)=>'<option value="'+i+'" '+(i===face?'selected':'')+'>'+faceName(i)+(E.viable(s,i)?' · 可走':' · 封闭')+'</option>').join('')+'</select>';
 $('faceNav').firstChild.onchange=e=>{face=+e.target.value;points=[];mask=0;render();save();};
 $('mode').textContent=puzzle?'残局 / '+PUZZLES[puzzle].title:'本地双人 / 对局';
 $('moveNo').textContent='手数 '+String(cursor).padStart(2,'0');
 $('turn').textContent=ended?player(cursor-1)+'方获胜':player(cursor)+'方执笔';
 const same=points.length===2&&points[0][0]===points[1][0];
 $('action').textContent=ended?'所有面的端点均不足，末手获胜。':!E.viable(s,face)?'此面无法落笔，请切换到可走的面。':!points.length?'点一枚浅橙色芽，选作起点。':points.length===1?'再选终点。余命至少两笔的芽可以自连。':same?'同圈落笔将面一分为二。':'跨圈落笔，将两条边界连为一圈。';
 $('from').textContent=label(points[0]);$('to').textContent=label(points[1]);
 const others=s.faces[face].map((r,i)=>({r,i})).filter(({i})=>points[0]?.[0]!==i);
 $('partition').innerHTML=same&&others.length?'分入新面的分量（可多选）<div>'+others.map(({r,i},j)=>'<label><input type="checkbox" data-bit="'+j+'" '+((mask & 1<<j)?'checked':'')+'>'+ (r.length===1?'孤芽 ':'边界 '+(i+1)+' · ')+memberNames(r)+'</label>').join('')+'</div>':'';
 $('partition').querySelectorAll('input').forEach(el=>el.onchange=()=>{mask^=1<<el.dataset.bit;redrawDiagram();drawEffect();});
 $('commit').disabled=points.length!==2;$('clear').disabled=!points.length;
 $('plotId').textContent='图 '+String(face+1).padStart(2,'0')+' / '+String(s.faces.length).padStart(2,'0');
 $('choiceList').innerHTML='';E.corners(s,face).forEach(({v,c,i})=>{const b=document.createElement('button');b.textContent=E.name(v)+'·'+(i+1)+' / 圈'+(c+1);b.disabled=points.length===2?!E.viable(s,face):!viableEnd([c,i]);b.onclick=()=>choose([c,i]);$('choiceList').append(b);});
 const study=matchStudy();
 if(ended){
   $('lesson').innerHTML='<b>所有面均已封闭。</b> <button id="inspectEnd">查看余命分布</button>';
   $('inspectEnd').onclick=()=>showIsolation(s);
 }else if(study){
   $('lesson').innerHTML=PUZZLES[study.id].note+' <button id="studyOpen">'+(study.move?'回看第 '+cursor+' 手':'对照推演')+'</button>';
   $('studyOpen').onclick=()=>openStudy(study.id,study.move||(points.length===2?selectedMove():null));
 }else $('lesson').textContent='同字母是同一芽。芽上的小点代表剩余可接笔数。';
 $('prev').disabled=cursor===0;$('next').disabled=cursor===book.moves.length;$('cursor').textContent=cursor+' / '+book.moves.length;
 $('history').innerHTML='';[null,...book.moves].forEach((m,k)=>{
   const b=document.createElement('button');
   if(m){const a=Ink.describe(snapshots[k-1],m);b.textContent=String(k).padStart(2,'0')+' '+a.pair+' / '+a.label;}
   else b.textContent='开局';
   b.classList.toggle('active',k===cursor);b.setAttribute('aria-current',k===cursor?'step':'false');b.onclick=()=>seek(k);$('history').append(b);
 });
 const strip=$('history'),active=strip.querySelector('.active');
 const item=active.getBoundingClientRect(),bounds=strip.getBoundingClientRect();
 if(item.right>bounds.right)strip.scrollLeft+=item.right-bounds.right;
 else if(item.left<bounds.left)strip.scrollLeft+=item.left-bounds.left;
 if(cursor){
   const a=Ink.describe(snapshots[cursor-1],book.moves[cursor-1]);
   $('stepDetail').innerHTML='<b>第 '+cursor+' 手 · '+faceName(a.from)+'</b><span>'+a.pair+'，生出 '+a.bud+'。'+(a.split?'分出'+faceName(a.next)+'。':a.label+'。')+(a.route?a.route+'。':'')+'</span>';
 }else $('stepDetail').textContent='开局 · '+s.n+' 枚孤芽，各有三笔余命。';
 redrawDiagram();drawEffect();
}
function drawEffect(){
 const area=$('effect'),s=current(),preview=points.length===2;
 const a=preview?Ink.describe(s,selectedMove()):cursor?Ink.describe(snapshots[cursor-1],book.moves[cursor-1]):null;
 const duplicate=s.faces[face].some(r=>new Set(r).size<r.length);
 const note=duplicate?'同字母共用余命，数字区分落笔位置。':'小点表示这枚芽还可接几笔。';
 if(!a||points.length===1){area.innerHTML='<div class="mapNote">'+note+'</div>';return;}
 function side(f){
    const stats=Ink.faceLife(a.result,f),names=stats.buds.join(' · ')||'无';
    const dests=a.allocations.filter(o=>o.dest===f).map(o=>o.label).join('、');
    return '<div class="side '+(f===a.next?'fresh':'')+'"><b>'+faceName(f)+'</b><span>活芽 '+names+'</span>'+(dests?'<em>'+dests+(f===a.next?' 进入此面':' 留在此面')+'</em>':'')+'</div>';
 }
 area.innerHTML='<div class="effectBar"><b>'+(preview?'落笔预览':'第 '+cursor+' 手')+'</b><span>'+faceName(a.from)+' / '+a.pair+' → 新芽 '+a.bud+'</span></div><div class="sides">'+side(a.from)+(a.split?side(a.next):'')+'</div><div class="mapNote">'+note+'</div>';
}
function seek(k){
 cursor=k;message('');
 const a=k?Ink.describe(snapshots[k-1],book.moves[k-1]):null;updateState(a?.focus);
}
function modal(title,html){$('dialogTitle').textContent=title;$('dialogBody').innerHTML=html;if(!$('dialog').open)$('dialog').showModal();}
$('close').onclick=()=>$('dialog').close();
$('rules').onclick=()=>modal('纸笔规则','<ol><li>芽最多连接三条线。从同一面的两个可用位置起笔，自连需要两笔余命。</li><li>在新线中间种一枚芽，它已有两条线。所有曲线都留在选中的面内。</li><li>同一圈上的两端会分出新面。新面沿圈的编号从较小位置走到较大位置，再沿新线折返；同位置自连时，新面在小环内。可勾选一起圈进去的其他边界或孤芽。</li><li>连接不同圈会把两圈并为一圈。同一芽可以在边界出现多次，桥也会经过两次。圈图把这些位置摊开，字母相同的芽共用余命。</li><li>两人轮流落笔。全盘无面可走时，上一手获胜。</li></ol><p>棋谱按钮可退回或重放。新开一局或从历史续走之前，可先导出旧棋谱。</p>');
$('new').onclick=()=>{modal('新对局','<p>两人共用一台设备。甲方先行，每枚初始芽各有三笔余命。</p><div class="row"><label>初始芽数 <select id="n">'+[1,2,3,4,5,6].map(n=>'<option '+(n===3?'selected':'')+'>'+n+'</option>').join('')+'</select></label><button id="start">开始新局</button></div>');$('start').onclick=()=>{book={format:'bud-1',n:+$('n').value,moves:[]};puzzle=null;cursor=0;$('dialog').close();message('');updateState();};};
$('library').onclick=()=>{modal('残局册','<p>从实走棋谱进入局面，双方继续轮流执笔。</p>'+['divide','corner','last'].map(k=>'<button class="puzzle" data-p="'+k+'"><b>'+PUZZLES[k].title+'</b><small>'+PUZZLES[k].note+' · 第 '+(PUZZLES[k].moves.length+1)+' 手</small></button>').join(''));
 $('dialogBody').querySelectorAll('[data-p]').forEach(b=>b.onclick=()=>{puzzle=b.dataset.p;book=makeBook(puzzle);cursor=book.moves.length;$('dialog').close();message('');updateState();});};
function commit(){
 const m=selectedMove(),a=Ink.describe(current(),m);
 book.moves=book.moves.slice(0,cursor).concat(m);cursor++;
 updateState(a.focus);message('第 '+cursor+' 手生出 '+a.bud+' 芽。');
}
$('commit').onclick=()=>{if(cursor<book.moves.length){modal('从此处续局','<p>续局将替换当前手之后的棋谱。</p><button id="branch">确认续局并落笔</button>');$('branch').onclick=()=>{$('dialog').close();commit();};}else commit();};
$('clear').onclick=()=>{points=[];mask=0;render();};$('prev').onclick=()=>seek(cursor-1);$('next').onclick=()=>seek(cursor+1);
$('exchange').onclick=()=>{modal('交换棋谱','<p>下框保存完整落笔顺序。复制给同伴，或粘贴对方的棋谱后载入。</p><textarea id="notation" aria-label="棋谱 JSON" spellcheck="false"></textarea><div class="row"><button id="copy">复制棋谱</button><button id="load">载入棋谱</button><button id="download">下载 JSON</button></div><p id="err" role="status" class="error"></p>');
 const ta=$('notation');ta.value=JSON.stringify(book);
 $('copy').onclick=async()=>{ta.select();try{await navigator.clipboard.writeText(ta.value);$('err').textContent='已复制';}catch{$('err').textContent='棋谱已选中，可以复制。';}};
 $('download').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(book,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='sprouts-'+book.n+'-'+book.moves.length+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
 $('load').onclick=()=>{try{if(ta.value.length>16000)throw Error('棋谱过长');const b=JSON.parse(ta.value),stages=E.replay(b);book={format:'bud-1',n:b.n,moves:b.moves.map(({f,a,b,mask})=>({f,a,b,mask}))};puzzle=null;cursor=book.moves.length;$('dialog').close();message('棋谱已核验并载入。');updateState(cursor?Ink.describe(stages[cursor-1],book.moves[cursor-1]).focus:0);}catch(e){$('err').textContent=e.message;}};};
const linkedStudy=new URLSearchParams(location.search).get('study');
window.addEventListener('resize',redrawDiagram);
if(linkedStudy==='inside'||linkedStudy==='outside'){
 const index=STUDIES.divide.findIndex(o=>sameMove(o.moves[0],{f:0,a:[0,1],b:[0,2],mask:linkedStudy==='inside'?1:0}));
 loadStudy('divide',index);
 const address=new URL(location.href);address.searchParams.delete('study');history.replaceState(null,'',address);
}else updateState(face);
