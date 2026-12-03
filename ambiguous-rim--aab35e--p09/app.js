'use strict';
(function run(){
 const art=ArtTools(Rim),$=s=>document.querySelector(s),list=(s)=>[...document.querySelectorAll(s)];
 const descriptions=['乱石间的浅汊刚被淹没。从对岸看，一片叶帆从船身中升起。','水淹过圆礁，深潭连成一片。另一岸的两叶帆一高一低。','退水在沙上留下窄颈的潮沟。换岸时，低伏的叶尖从舟尾卷起。'];
 const state={index:0,mode:'model',az:32,el:32,fold:0,side:'A',axis:'azimuth'};
 const scene=()=>Rim.scenes[state.index],number=()=>String(state.index+1).padStart(2,'0');
 function drawStage(){
 const s=scene(),g=Rim.mesh(s),side=Math.abs(state.az)<=90?'A':'B',az=state.az,el=state.el;
 let inner='',status='';
 if(state.mode==='projection'){
 const actual=g.ring.map(p=>{const q=Rim.project(p,az,el,Rim.settings.distance);return [q.x,-q.y];});
 const nominal=art.silhouette(s,side);
 inner='<g transform="translate(340 160) scale(6)"><path d="'+nominal+'" fill="'+s.color+'" fill-opacity=".27" stroke="'+s.color+'" stroke-width=".45" stroke-dasharray="1.3 .85"/><path d="'+art.path(actual,true)+'" fill="none" stroke="#fff0cb" stroke-width=".42"/></g>';
 status='虚线为'+side+'岸目标 · 实线为实际投影';
 }else{
 inner=art.sculpture(s,az,el,state.mode==='fold'?state.fold/100:1);
 status=state.mode==='fold'?'同一张纸带 · 随滑杆沿折线合拢':'拖动纸雕，或用方位滑杆绕岸观测';
 }
 const compass='<g transform="translate(633 255)" fill="none" stroke="#ccdac1" stroke-width="1.1"><circle r="16" opacity=".4"/><g transform="rotate('+az+')"><path d="M0 -19 L4 -8 L0 -10 L-4 -8Z" fill="#ebc99b" stroke="none"/><path d="M0 10v6"/></g></g>';
 $('#stage').innerHTML='<title>'+s.name+' · '+({model:'立体口缘',projection:'有限距离投影',fold:'纸带展开'}[state.mode])+'</title>'+art.terrain(state.index+1)+inner+compass;
 $('#view-status').textContent=status;
 $('#coordinates').textContent='AZ '+az+'°  /  EL '+el+'°';
 $('#mode-label').textContent={model:'RIM STUDY',projection:'PROJECTION',fold:'DEVELOPMENT'}[state.mode];
 $('#azimuth').value=az;$('#elevation').value=el;$('#fold').value=state.fold;
 $('#az-value').value=az+'°';$('#el-value').value=el+'°';$('#fold-value').value=state.fold+'%';
 $('#el-field').hidden=state.mode==='fold';$('#fold-field').hidden=state.mode!=='fold';
 list('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===state.mode)));
 list('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(state.el===32&&state.mode!=='fold'&&(b.dataset.view==='A'?az===0:Math.abs(az)===180))));
 }
 function drawChart(){
 const data=Rim.scan(scene(),state.side,state.axis),limit=Rim.settings.limit;
 const high=Math.max(4,Math.ceil(Math.max(...data.map(p=>p.error))/2)*2);
 const X=a=>30+(a+12)*11.2,Y=e=>89-e/high*73;
 const trace=data.map(p=>[X(p.angle),Y(p.error)]);
 const svg=$('#chart'),label=(x,y,s)=>'<text x="'+x+'" y="'+y+'" fill="#425c4b" font-family="monospace" font-size="10">'+s+'</text>';
 svg.innerHTML='<title>'+state.side+'岸眼位误差</title><path d="M30 12V89H301" fill="none" stroke="#9da78f"/><path d="M30 '+Y(limit)+'H300" stroke="#9c603d" stroke-dasharray="4 3"/><path d="'+art.path(trace)+'" fill="none" stroke="#24564a" stroke-width="2.4"/>'+label(2,Y(high)+4,high+' mm')+label(3,Y(limit)+3,'2')+label(19,106,'−12°')+label(161,106,'0°')+label(274,106,'+12°');
 const qualified=data.filter(p=>p.error<=limit);
 $('#tolerance').textContent='在 2 mm 以内：'+(qualified.length?qualified[0].angle+'° 至 +'+qualified.at(-1).angle+'°':'无采样点')+'（1° 采样）';
 }
 function selectScene(index){
 state.index=index;
 const s=scene(),g=Rim.mesh(s);
 $('#scene-title').textContent=s.name+' / '+s.site;$('#page-no').textContent=number()+' / 03';$('#specimen-title').textContent=s.site;$('#specimen-text').textContent=descriptions[index];
 list('[data-view]').forEach(b=>b.querySelector('svg').innerHTML=art.profile(s,b.dataset.view));
 $('#width').textContent=s.width+' mm';$('#length').textContent=g.length.toFixed(1)+' mm';
 $('#get-pdf').href='patterns/'+s.id+'.pdf';$('#open-pdf').href=$('#get-pdf').href;$('#get-svg').href='patterns/'+s.id+'.svg';$('#get-obj').href='meshes/'+s.id+'.obj';
 list('[data-index]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.index)===index)));drawStage();drawChart();
 }
 $('#scene-list').innerHTML=Rim.scenes.map((s,i)=>'<button class="scene" data-index="'+i+'" aria-pressed="false"><span><strong>'+s.name+'</strong><small>'+s.site+'</small></span>'+art.galleryArt(s)+'</button>').join('');
 list('[data-index]').forEach(b=>b.onclick=()=>selectScene(Number(b.dataset.index)));
 list('[data-mode]').forEach(b=>b.onclick=()=>{state.mode=b.dataset.mode;if(state.mode==='fold'){state.az=0;state.el=32;}if(state.mode==='projection'){state.az=Math.abs(state.az)<=90?0:180;state.el=32;}drawStage();});
 list('[data-view]').forEach(b=>b.onclick=()=>{if(state.mode==='fold')state.mode='model';state.az=b.dataset.view==='A'?0:180;state.el=32;state.side=b.dataset.view;$('#scan-side').value=state.side;drawStage();drawChart();});
 for(const [id,key] of [['azimuth','az'],['elevation','el'],['fold','fold']])$('#'+id).oninput=e=>{state[key]=Number(e.target.value);drawStage();};
 $('#reset').onclick=()=>{Object.assign(state,{mode:'model',az:32,el:32,fold:0});drawStage();};
 $('#scan-side').onchange=e=>{state.side=e.target.value;drawChart();};$('#scan-axis').onchange=e=>{state.axis=e.target.value;drawChart();};
 const stage=$('#stage');let drag=null;
 stage.onpointerdown=e=>{drag={x:e.clientX,az:state.az,id:e.pointerId};stage.setPointerCapture(e.pointerId);};
 stage.onpointermove=e=>{if(!drag||e.pointerId!==drag.id)return;state.az=Math.round(((drag.az+(e.clientX-drag.x)*.65+540)%360)-180);drawStage();};
 stage.onpointerup=stage.onpointercancel=()=>{drag=null;};
 selectScene(0);
})();
