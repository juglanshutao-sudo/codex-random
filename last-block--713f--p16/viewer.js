'use strict';
const {report,compressedGrid} = window.ATLAS;
const [width,height]=report.grid;
const rows=[], bytes=Uint8Array.from(atob(compressedGrid),x=>x.charCodeAt(0));
let offset=0;
for(let y=0;y<height;y++){
  let x=0,row=[];
  while(x<width){x+=bytes[offset]+256*bytes[offset+1];row.push([x,bytes[offset+2]]);offset+=3;}
  rows.push(row);
}
function at(x,y){
  if(x<0||x>=width||y<0||y>=height)return 0;
  const row=rows[y];let lo=0,hi=row.length-1;
  while(lo<hi){let mid=(lo+hi)>>1;if(x<row[mid][0])hi=mid;else lo=mid+1;}
  return row[lo][1];
}
const cn=['稻黄','陶红','汊青','夜墨'];
const captions=['首刀刻去纸白。第一幅的圆日和白鹭颈部已分开。','从凸面挖去要保留稻黄的部分。第二幅的金色圆日从陶红天空里显出来。','第三刀留下陶红。汊青把三段水面接到同一道潮线上。','最后一次保住汊青，只让鸟身、芦影和翼尖接到夜墨。'];
const id=k=>document.getElementById(k);
let stage=1,face='proof',point=null;
function paintPick(){
  const mark=id('mark');
  if(!point){mark.style.display='none';return;}
  const [x,y]=point;
  const screenX=face==='proof'?x:width-1-x;
  mark.style.display='block';mark.style.left=(screenX+.5)/width*100+'%';mark.style.top=(y+.5)/height*100+'%';
  let got=[];
  for(let n=0;n<stage;n++){
    const [dx,dy]=report.states[n].offset;
    if(at(x-dx,y-dy)>=n+1)got.push(cn[n]);
  }
  let d=at(x,y);
  let location=face==='proof'?'纸面':'镜像版面';
  id('pick').textContent=location+' ('+screenX+', '+y+') · 同位版面设计'+(d?'停于'+cn[d-1]:'留纸白')+
    ' · 依已印各道的实际偏移，纸面 ('+x+', '+y+') 收到'+(got.length?' '+got.join(' → '):'纸白（无墨）')+'。';
}
function render(){
  const row=report.states[stage-1], tag=String(stage).padStart(2,'0');
  document.querySelectorAll('[data-s]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.s===stage)));
  document.querySelectorAll('[data-f]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.f===face)));
  id('proof').src='output/'+face+'-'+tag+'.jpg';
  id('proof').alt=cn[stage-1]+(face==='proof'?'叠印后的纸面':'上墨前的镜像版面');
  id('cut').href='output/cut-'+tag+'.svg';
  const pct=n=>(100*n/width/height).toFixed(1)+'%';
  id('measure').innerHTML='<span>本刀刻除 '+pct(row.new_cut)+'</span><span>凸面剩余 '+pct(row.remaining)+'</span><span>本印纸面偏移 ('+row.offset.join(', ')+') 格</span>';
  id('caption').textContent=face==='proof'?captions[stage-1]:'从木版面看，左右与纸上相反。砖红是本刀新刻，浅木色是以前刻去的部分，深色是仍能着墨的凸面。';
  paintPick();
}
document.querySelectorAll('[data-s]').forEach(b=>b.onclick=()=>{stage=+b.dataset.s;render();});
document.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{face=b.dataset.f;render();});
id('proofbox').onclick=e=>{
  const r=e.currentTarget.getBoundingClientRect();
  let x=Math.min(width-1,Math.max(0,Math.floor((e.clientX-r.left)*width/r.width)));
  let y=Math.min(height-1,Math.max(0,Math.floor((e.clientY-r.top)*height/r.height)));
  point=[face==='proof'?x:width-1-x,y];paintPick();
};
id('proofbox').onkeydown=e=>{
  const go={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1],Enter:[0,0],' ':[0,0]}[e.key];
  if(!go)return;e.preventDefault();
  const [x,y]=point||[width>>1,height>>1],step=e.shiftKey?10:1;
  point=[Math.max(0,Math.min(width-1,x+go[0]*step*(face==='proof'?1:-1))),Math.max(0,Math.min(height-1,y+go[1]*step))];
  paintPick();
};
render();
const witness=report.witness;
id('witness-note').textContent='鹭喙根部的纸面格 ('+witness.paper.join(', ')+') 原应接到四道墨。第三印错开两格，落到已经刻去的地方，第四印又接到夜墨。全版有 '+witness.nonprefix_registered.toLocaleString('zh-CN')+' 格出现跳墨，完全对齐时为 '+witness.nonprefix_aligned+' 格。';
id('show-witness').onclick=()=>{stage=4;face='proof';point=[...witness.paper];render();id('proofbox').focus({preventScroll:true});id('press').scrollIntoView();};
