'use strict';
const $=id=>document.getElementById(id);
const fields=['side','width','seam','offset'];
let state, pathIndex=0, step=0, unit='in', lastGood=null;
const number=x=>Number(x.toFixed(3)).toLocaleString('en-US',{maximumFractionDigits:3});
const measurement=x=>number(x)+' '+unit;
function renderDrawing(){
  if(!state) return;
  const s=state, active=s.paths[pathIndex].members[step];
  const w=Math.max(330,Math.min(900,$('drawing').clientWidth || 700));
  const margin=w<500?27:40, factor=(w-2*margin)/(s.depth*3);
  const top=w<500?31:40, bottom=27, h=s.depth*factor+top+bottom;
  const X=x=>+(margin+x*factor).toFixed(3), Y=y=>+(top+y*factor).toFixed(3);
  const point=(x,y)=>X(x)+','+Y(y);
  const line=(x,y,u,v,style)=>'<line x1="'+X(x)+'" y1="'+Y(y)+'" x2="'+X(u)+'" y2="'+Y(v)+'" '+style+'/>';
  const label=(x,y,word,more='')=>'<text x="'+x+'" y="'+y+'" '+more+'>'+word+'</text>';
  const width=2*s.depth, inset=Math.SQRT2*s.seam;
  const stripe=(lo,hi,fill)=>'<polygon points="'+[point(lo,lo),point(width+lo,lo),point(width+hi,hi),point(hi,hi)].join(' ')+'" fill="'+fill+'"/>';
  let d='<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="平行四边形裁图，布行 '+active+' 高亮。实线裁切，虚线配对。" viewBox="0 0 '+w+' '+h+'"><defs><pattern id="weave" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M0 0H5 M0 0V5" fill="none" stroke="#739182" stroke-width=".35"/></pattern><pattern id="waste" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M-2 2L2 -2 M0 6L6 0 M4 8L8 4" stroke="#798479" stroke-width="1"/></pattern></defs>';
  d+=stripe(0,s.depth,'#c9d4bc')+stripe(0,s.depth,'url(#weave)')+stripe((active-1)*s.width,active*s.width,'#e7aa80');
  if(s.remnant>1e-10*s.width)d+=stripe(s.rows*s.width,s.depth,'url(#waste)');
  d+='<polygon points="'+[point(0,0),point(width,0),point(width+s.depth,s.depth),point(s.depth,s.depth)].join(' ')+'" fill="none" stroke="#233e34" stroke-width="1.7"/>';
  d+=line(width,0,s.depth,s.depth,'stroke="#596e5d" stroke-dasharray="2 4" stroke-width="1.4"');
  const every=Math.max(1,Math.ceil(14/(factor*s.width)));
  s.marks.forEach(({y,left,right},i)=>{
    d+=line(y,y,y+width,y,'stroke="#344e40" stroke-width="1"');
    const shown=i%every===0 || i===s.rows && (i%every)*factor*s.width>12;
    for(const [name,x,side] of [['L',left,-1],['R',right,1]]){
      d+='<circle cx="'+X(x)+'" cy="'+Y(y)+'" r="2" fill="#983d22"/>';
      if(shown) d+=label(side<0?X(y)-4:X(y+width)+4,Y(y)+3,name+i,'font-size="12" text-anchor="'+(side<0?'end':'start')+'"');
    }
  });
  d+=line(inset,0,s.depth+inset,s.depth,'stroke="#a54729" stroke-dasharray="5 3" stroke-width="1.8"');
  d+=line(width-inset,0,width+s.depth-inset,s.depth,'stroke="#a54729" stroke-dasharray="5 3" stroke-width="1.8"');
  d+=label(X(0),top-13,'布背 · 斜边','font-size="12" fill="#354e40"');
  for(const origin of [inset,width-inset]){
    d+='<circle cx="'+X(origin)+'" cy="'+Y(0)+'" r="3.3" fill="#fffaf0" stroke="#8e381d" stroke-width="1.8"/>';
  }
  const mid=(active-.5)*s.width;
  if(factor*s.width>15)d+=label(X(s.depth+mid),Y(mid)+4,'行 '+active+' →','text-anchor="middle" font-size="12" font-weight="bold" fill="#3a3023"');
  $('drawing').innerHTML=d+'</svg>';
}
function trace(){
  const path=state.paths[pathIndex], active=path.members[step];
  const dest=active+state.offset;
  $('current').textContent='当前布行 '+active+' · '+(path.closed?'两端相接，回到本行。':dest>=1 && dest<=state.rows?'从右端接入左端布行 '+dest+'。':'右端外露，此条结束。');
  $('next').disabled=path.members.length===1;
  $('next').textContent=step===path.members.length-1?'回到起点 ↺':'追踪下一行 →';
  renderDrawing();
}
function remember(){
  if(!state)return;
  lastGood={...exampleProject,unit,pathIndex,step,...Object.fromEntries(fields.map(k=>[k,state[k]]))};
  try{localStorage.setItem(projectKey,JSON.stringify(lastGood));$('saved').textContent='有效修改与走线位置已在此浏览器保存。';}
  catch{$('saved').textContent='此浏览器无法保存到本机，请导出方案。';}
}
function refresh(position){
  try{
    const values=Object.fromEntries(fields.map(k=>[k,$(k).valueAsNumber]));
    state=biasPlan(values);
  }catch(error){
    $('export').disabled=true;$('revert').hidden=!lastGood;state=null;$('error').textContent=error.message;$('error').hidden=false;$('output').hidden=true;$('print').disabled=true;return;
  }
  const s=state;
  try{
    const sheet=biasRuler.dimensions(s,unit);
    $('ruler').disabled=false;$('rulerspec').textContent='A4 横向 · '+sheet.pages+' 页 · 100%';
  }catch(e){$('ruler').disabled=true;$('rulerspec').textContent=e.message;}
  $('export').disabled=false;$('revert').hidden=true;
  $('error').hidden=true;$('output').hidden=false;$('print').disabled=false;
  $('spec').textContent=measurement(s.side)+' 方布 / '+measurement(s.width)+' 裁条 / '+measurement(s.seam)+' 缝份 / 错位 '+s.offset+' 行';
  $('count').textContent=s.rows+' 行';$('scrap').textContent=measurement(s.remnant);$('budget').textContent=measurement(s.budget);
  const open=!s.paths[0].closed, overlap=Math.abs(s.offset)<s.rows;
  $('verdict').textContent=!open?s.rows+' 个闭环':!overlap?'布行无重叠':s.paths.length===1?'一条连续包边':s.paths.length+' 条独立包边';
  $('explain').textContent=(!open?'同号对齐会把每行首尾缝合。要获得连续包边，将错位改成 1 或 −1。':!overlap?'两端没有整行布面可以缝合。请减小错位，再做成管。':s.paths.length===1?'每一行只经过一次，两头外露。':'每条路径各有两个外露端。要获得一条连续包边，将错位改成 1 或 −1。')+' 总预算取完整行的缝线间距之和，面积上限 '+measurement(s.ceiling)+'。';
  $('longest').textContent=!open?'无开口条':!overlap?'未成管':measurement(Math.max(...s.paths.map(p=>p.members.length))*s.span);
  pathIndex=position?.pathIndex ?? 0;step=position?.step ?? 0;
  $('routes').innerHTML=s.paths.map((p,i)=>'<p class="route">'+(p.closed?'环':'条')+' '+(i+1)+'　'+p.members.join(' → ')+(p.closed?' ↺':'　·　'+measurement(p.members.length*s.span))+'</p>').join('');
  $('path').innerHTML=s.paths.map((p,i)=>'<option value="'+i+'">'+(p.closed?'环':'布条')+' '+(i+1)+'</option>').join('');
  $('pins').innerHTML=overlap?s.pairs.map(({r,l,along,to})=>'<tr><td>R'+r+'</td><td>'+measurement(along)+'</td><td>L'+l+'</td><td>'+measurement(to)+'</td></tr>').join(''):'<tr><td colspan="4">没有可缝合的整行。</td></tr>';
  $('path').value=String(pathIndex);trace();remember();
}
function applyProject(doc){
  unit=doc.unit;$('unit').value=unit;
  fields.forEach(k=>$(k).value=doc[k]);refresh(doc);
}
fields.forEach(id=>$(id).addEventListener('input',()=>{$('filemsg').textContent='';refresh();}));
$('unit').addEventListener('change',()=>{
  const nextUnit=$('unit').value, factor=nextUnit==='cm'?2.54:1/2.54;
  for(const key of fields.slice(0,3)){
    const input=$(key);
    if(Number.isFinite(input.valueAsNumber)) input.value=Number((input.valueAsNumber*factor).toPrecision(14));
  }
  unit=nextUnit;refresh({pathIndex,step});
});
$('reset').addEventListener('click',()=>{
  $('filemsg').textContent='';unit='in';$('unit').value=unit;fields.forEach((k,i)=>$(k).value=[18,2.25,.25,1][i]);refresh();
});
$('path').addEventListener('change',()=>{pathIndex=Number($('path').value);step=0;trace();remember();});
$('next').addEventListener('click',()=>{step=(step+1)%state.paths[pathIndex].members.length;trace();remember();});
$('print').addEventListener('click',()=>window.print());
$('ruler').addEventListener('click',()=>{if(state)downloadFile(biasRuler.make(state,unit),'application/pdf','bias-stitch-ruler.pdf');});
window.addEventListener('resize',renderDrawing);
$('revert').addEventListener('click',()=>{if(lastGood)applyProject(lastGood);});
$('export').addEventListener('click',()=>downloadFile(JSON.stringify(lastGood,null,2)+'\n','application/json','bias-tube-plan.json'));
$('import').addEventListener('click',()=>$('upload').click());
$('upload').addEventListener('change',async()=>{
  const file=$('upload').files[0];
  if(!file)return;
  try{
    if(file.size>32768)throw Error('方案文件超过 32 KB。');
    const loaded=readProject(await file.text());
    applyProject(loaded);$('filemsg').textContent='已打开方案。';
  }catch(e){$('filemsg').textContent=e.message+' 当前方案已保留。';}
  $('upload').value='';
});
let starting=exampleProject;
try{
  const stored=localStorage.getItem(projectKey);
  if(stored)starting=readProject(stored);
}catch{$('filemsg').textContent='本机方案无法读取，已打开示例。可从导出文件恢复。';}
applyProject(starting);
