const el=id=>document.getElementById(id);
const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
let mode='glove',selected=0,t=Ladder.stop(0),playing=false,paused=false,handle=0,lastTime=0,hold=0,displayed='';
const tabs=Array.from({length:6},(_,i)=>{
  const b=document.createElement('button'); b.textContent=String(i+1).padStart(2,'0');b.setAttribute('aria-label','第'+(i+1)+'扇窗');b.onclick=()=>jump(i);el('tabs').append(b);return b;
});
function draw(){
  const time=Ladder.stop(selected),p=Ladder.pose(mode,time,selected),key=(selected+1)+p.face,cap=captions[key], ns='http://www.w3.org/2000/svg';
  if(displayed!==key){
    displayed=key;el('picture').src='art/'+key+'.svg';el('picture').alt=cap.story;el('title').textContent=cap.title;el('story').textContent=cap.story;
    el('folio').textContent='第 '+(selected+1)+' 扇窗　／　'+key+' 面';
    el('ribbons').replaceChildren(...Ladder.faceLanes(mode,time,selected).map(l=>{const r=document.createElement('span');r.className='ribbon';r.style.left=(l.x-1.5)/66*100+'%';return r}));
    tabs.forEach((b,i)=>{b.classList.toggle('chosen',i===selected);b.setAttribute('aria-pressed',String(i===selected))});
  }
  const svg=el('profile');svg.replaceChildren();
  function add(tag,attrs,str){const node=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,v));if(str)node.textContent=str;svg.append(node)}
  add('line',{x1:107,y1:8,x2:107,y2:254,stroke:'#c8c1ac','stroke-dasharray':'2 4'});
  for(let i=0;i<6;i++){
    const q=Ladder.pose(mode,t,i),pt=e=>[107+e[1]*.52,9+e[0]*.445], [nx,ny]=pt(q.n),[sx,sy]=pt(q.s), color=i===selected?'#214ea9':'#7d816f';
    add('line',{x1:nx,y1:ny,x2:sx,y2:sy,stroke:color,'stroke-width':i===selected?4:2.5});add('circle',{cx:nx,cy:ny,r:2.25,fill:color});
    add('text',{x:44,y:(ny+sy)/2+4,fill:color,'font-size':10},(i+1)+(q.face==='edge'?'·':q.face));
  }
  const panels=Array.from({length:6},(_,i)=>Ladder.pose(mode,t,i));
  const depth=q=>q.z+(Number.isInteger(t)&&t>0&&t<6&&q.i===t-1?(q.face==='B'?0.01:-0.01):0);
  panels.sort((a,b)=>depth(a)-depth(b)).forEach(q=>{
    const y=9+Math.min(q.n[0],q.s[0])*.445,h=Math.abs(q.n[0]-q.s[0])*.445;
    if(q.face==='edge'){add('line',{x1:4,y1:y,x2:34,y2:y,stroke:'#283b35'});return}
    add('image',{x:4,y,width:29.37,height:h,href:'art/'+(q.i+1)+q.face+'.svg',preserveAspectRatio:'none'});
    Ladder.faceLanes(mode,t,q.i).forEach(l=>add('rect',{x:4+(l.x-1.5)*.445,y,width:1.335,height:h,fill:'#ecddae'}));
  });
  const laneNames=Ladder.faceLanes(mode,time,selected).map(l=>l.name).join('、');
  const faceText=key+' 面 · '+p.top+' 端朝上 · '+(laneNames?'可见 '+laneNames+' 带':'面前无带');
  el('position').textContent=faceText;
  if(el('inspector').open){
    el('focusTitle').textContent=key+' 面 · '+cap.title;
    el('poseReadout').textContent=faceText;
    el('poseFocus').replaceChildren(...Array.from(svg.children,n=>n.cloneNode(true)));
    el('focusPrev').disabled=selected===0;el('focusNext').disabled=selected===5;
  }
  el('prev').disabled=selected===0;el('next').disabled=selected===5;el('play').textContent=playing?'暂停':paused?'继续翻动':'从头翻动';
}
function cancel(){playing=false;paused=false;cancelAnimationFrame(handle)}
function jump(i){cancel();selected=Math.max(0,Math.min(5,i));t=Ladder.stop(selected);draw()}
function tick(now){
  const dt=Math.min(.12,(now-lastTime)/1000);lastTime=now;
  if(hold>0)hold-=dt;
  else{
    const target=t<Ladder.stop(0)?0:Math.min(5,selected+1),stop=Ladder.stop(target);
    t=Math.min(stop,t+dt*1.8);
    if(t>=stop){selected=target;hold=.53;if(target===5)playing=false}
  }
  if(!reduced.matches || hold>0 || !playing)draw();
  if(playing)handle=requestAnimationFrame(tick);
}
function play(){
  if(playing){playing=false;paused=true;cancelAnimationFrame(handle);draw();return}
  if(!paused){selected=0;t=0;hold=0}
  paused=false;playing=true;lastTime=performance.now();draw();handle=requestAnimationFrame(tick);
}
el('play').onclick=play;el('prev').onclick=()=>jump(selected-1);el('next').onclick=()=>jump(selected+1);
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{
  mode=b.dataset.mode;document.querySelectorAll('[data-mode]').forEach(v=>v.setAttribute('aria-pressed',String(v===b)));jump(0);
});
document.addEventListener('keydown',e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||el('inspector').open)return;
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();jump(selected+(e.key==='ArrowRight'?1:-1))}
  if(e.code==='Space' && !['BUTTON','A','SUMMARY'].includes(document.activeElement?.tagName)){e.preventDefault();play()}
});
draw();

el('inspect').onclick=()=>{el('inspector').showModal();jump(selected)};
el('closeInspect').onclick=()=>el('inspector').close();
el('focusPrev').onclick=()=>jump(selected-1);
el('focusNext').onclick=()=>jump(selected+1);
