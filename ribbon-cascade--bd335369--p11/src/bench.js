// A bench plan uses the flat assembly orientation: the north edge always faces away.
let laneName='C', layer='inner';
const boardPick=el('benchBoard');
for(let i=1;i<=Ladder.count;i++)boardPick.add(new Option(i+' 号板',i));
function chooseGroup(attribute,value){
  document.querySelectorAll('['+attribute+']').forEach(b=>b.setAttribute('aria-pressed',String(b.getAttribute(attribute)===value)));
}
function showView(view){
  chooseGroup('data-view',view);el('readingView').hidden=view!=='reading';el('benchView').hidden=view!=='bench';
  if(view==='bench'){boardPick.value=String(selected+1);drawBench()}
}
function drawBench(){
  const board=Number(boardPick.value);
  const atEnd=board===Ladder.count;
  document.querySelector('[data-layer="free"]').disabled=atEnd;
  if(atEnd)layer='inner';
  chooseGroup('data-layer',layer);chooseGroup('data-lane',laneName);
  const span=Ladder.route(board,laneName,layer),inner=layer==='inner';
  const plot=el('routePlot'),ns='http://www.w3.org/2000/svg';plot.replaceChildren();
  function part(tag,attributes,label){
    const node=document.createElementNS(ns,tag);
    for(const [k,v] of Object.entries(attributes))node.setAttribute(k,v);
    if(label)node.textContent=label;plot.append(node);return node;
  }
  const x=mm=>65+mm*1.8, y=edge=>edge==='N'?28:edge==='S'?168.4:98.2;
  const ink=laneName==='C'?'#9b4029':'#204ca0',sx=x(span.x),sy=y(span.start),ey=y(span.end);
  part('title',{id:'routeTitle'},board+' 号板，'+laneName+' 带，'+span.start+' 至 '+span.end);
  part('rect',{x:65,y:28,width:118.8,height:140.4,fill:inner?'#e9d7b8':'#caceb4',stroke:'#48584e'});
  part('text',{x:8,y:34,'font-size':13},'N 远');part('text',{x:8,y:172,'font-size':13},'S 近');
  part('line',{x1:55,x2:191,y1:y('中线'),y2:y('中线'),stroke:'#838475','stroke-dasharray':'3 3'});
  for(const l of Ladder.lanes){
    part('line',{x1:x(l.x),x2:x(l.x),y1:28,y2:168.4,stroke:'#acaa99','stroke-width':1});
    part('text',{x:x(l.x),y:19,'text-anchor':'middle',fill:l.name===laneName?ink:'#5c635a','font-size':13,'font-weight':700},l.name);
  }
  const d=ey>sy?1:-1, pad=9;
  if(inner){
    part('line',{x1:sx,x2:sx,y1:sy,y2:ey,stroke:ink,'stroke-opacity':.3,'stroke-width':5.4});
    const startGlue=span.start==='中线'?sy:sy+d*pad,endGlue=span.end==='中线'?ey:ey-d*pad;
    part('line',{x1:sx,x2:sx,y1:startGlue,y2:endGlue,stroke:ink,'stroke-width':5.4});
  }else part('line',{x1:sx,x2:sx,y1:sy,y2:ey,stroke:ink,'stroke-width':5.4,'stroke-dasharray':'5 3'});
  part('circle',{cx:sx,cy:sy,r:4,fill:'#f8f2df',stroke:ink,'stroke-width':2});
  part('path',{d:'M '+(sx-5)+' '+(ey-d*8)+' L '+sx+' '+ey+' L '+(sx+5)+' '+(ey-d*8),fill:'none',stroke:ink,'stroke-width':3});
  part('text',{x:124,y:190,'text-anchor':'middle','font-size':11},'空心圆起带 · 箭头收带');
  el('routeHeading').textContent=board+' 号板 · '+laneName+' 带';
  el('routeInfo').textContent=(inner?'夹层内':'板间')+'：'+span.first+' → '+span.last+'。从'+span.start+'走向'+span.end+'，带中心距左边 '+span.x+' mm。';
  el('routeCheck').textContent=inner?(atEnd?'到中线剪尾，盖 6A。第六板为终端。':'将深色段粘在两片之间。短边向内 5 mm 留作绕边。'):'从本板 A 图面跨到下一板 B 图面。虚线整段留空，两端可绕边。';
}
el('inspect').addEventListener('click',()=>showView('reading'));
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>showView(b.dataset.view));
document.querySelectorAll('[data-lane]').forEach(b=>b.onclick=()=>{laneName=b.dataset.lane;drawBench()});
document.querySelectorAll('[data-layer]').forEach(b=>b.onclick=()=>{layer=b.dataset.layer;drawBench()});
boardPick.onchange=drawBench;
