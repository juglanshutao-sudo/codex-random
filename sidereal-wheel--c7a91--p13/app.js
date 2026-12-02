'use strict';
const el=id=>document.getElementById(id);
const places={tokyo:[35.68,139.69],london:[51.51,-0.13],cape:[-33.92,18.42],sydney:[-33.87,151.21]};
const first=Date.parse('1900-01-01T00:00:00Z'),last=Date.parse('2099-12-31T23:59:59Z');
let state=null,drag=null;
const utcField=el('utc'),wheel=el('wheel');
function utcText(ms){return new Date(ms).toISOString().slice(0,19);}
function numberField(id){const input=el(id);return input.value.trim()===''?NaN:input.valueAsNumber;}
function message(s){el('error').hidden=!s;el('error').textContent=s;}
function setButtons(valid){for(const id of ['target','transit','back','fwd','print','save'])el(id).disabled=!valid;}
function update(){
 const lat=numberField('lat'),lon=numberField('lon'),ms=Date.parse(utcField.value+'Z');
 let problem='';
 if(!Sky.validLatitude(lat))problem='请输入南北纬 5° 至 90° 内的有效纬度。';
 else if(!Number.isFinite(lon)||Math.abs(lon)>180)problem='请输入 −180° 至 +180° 之间的经度。';
 else if(!Number.isFinite(ms)||ms<first||ms>last)problem='请输入 1900 至 2099 年的完整 UTC 日期和时刻。';
 setButtons(!problem);message(problem);
 wheel.parentElement.classList.toggle('paused',Boolean(problem));
 if(problem){
   state=null;drag=null;
   wheel.setAttribute('aria-disabled','true');wheel.setAttribute('tabindex','-1');
   wheel.replaceChildren();
   for(const id of ['hemi','vis','count','read-name','read-pos']) el(id).textContent='';
   for(const id of ['lst','alt']) el(id).textContent='—';
   el('cardtitle').textContent='年度换算卡';
   el('months').replaceChildren();el('worked').textContent='请先修正观测设置。';
   el('skylabel').textContent='PAUSED';el('empty').hidden=false;
   return;
 }
 wheel.removeAttribute('aria-disabled');wheel.setAttribute('tabindex','0');
 el('skylabel').textContent='LIVE SKY';el('empty').hidden=true;
 const lst=Sky.sidereal(ms,lon),stars=STARS.map(s=>Sky.epochStar(s,ms)),target=el('target').value;
 state={lat,lon,ms,lst,stars,target};
 wheel.innerHTML=Chart.screen(state);
 renderCalendar(state);
 const star=stars.find(s=>s.name===target),alt=Sky.altitude(lat,star.dec,lst-star.ra);
 const [h,m,s]=Chart.clock(lst).split(':');
 el('lst').textContent=h+'ʰ '+m+'ᵐ '+s+'ˢ';
 el('alt').textContent=(alt>=0?'+':'−')+Math.abs(alt).toFixed(1)+'°';
 el('vis').textContent=alt>=0?'高度 · 地平以上':'高度 · 地平以下';
 const bearing=Sky.azimuth(lat,star.dec,lst-star.ra);
 el('read-name').textContent=(Chart.names[star.name]||'目标')+' · '+star.name;
 el('read-pos').textContent='高度 '+el('alt').textContent+' / '+(bearing===null?'方位未定义':'方位 '+bearing.toFixed(1)+'°');
 const count=stars.filter(s=>Sky.altitude(lat,s.dec,lst-s.ra)>=0).length;
 el('count').textContent='地平以上 '+count+' / '+stars.length+' 星';
 el('hemi').textContent=(lat>0?'NORTHERN':'SOUTHERN')+'  /  '+Math.abs(lat).toFixed(2)+'° '+(lat>0?'N':'S');
}
function renderCalendar({ms,lon}) {
 const date=new Date(ms),year=date.getUTCFullYear(),month=date.getUTCMonth();
 const bases=Sky.paperYear(year,lon),setting=Sky.paperSetting(ms,bases);
 el('cardtitle').textContent=year+' 年 · '+Math.abs(lon).toFixed(2)+'° '+(lon<0?'W':'E');
 const rows=[];
 for(let start=0;start<12;start+=4){
   rows.push('<tr>'+bases.slice(start,start+4).map((b,i)=>'<th>'+(start+i+1)+'月</th><td>'+Chart.minutesText(b)+'</td>').join('')+'</tr>');
 }
 el('months').innerHTML=rows.join('');
 el('worked').textContent=(month+1)+' 月 '+date.getUTCDate()+' 日：基数 '+Chart.minutesText(setting.base)+'，加 '+setting.dayOffset+' × 3 分 56 秒、UTC '+utcText(ms).slice(11)+' 和 '+setting.hourCorrection+' 秒，得到盘缘 '+Chart.clock(setting.seconds/3600)+'。';
}
function changeTime(ms){
 const rounded=Math.round(ms/1000)*1000;
 if(rounded<first||rounded>last){message('此操作超出 1900 至 2099 年的支持范围。');return;}
 utcField.value=utcText(rounded);update();
}
for(const star of STARS){
 const name=Chart.names[star.name],opt=new Option(name?name+' · '+star.name:star.name,star.name);
 el('target').add(opt);
}
el('target').value='Betelgeuse';
el('station').addEventListener('change',e=>{
 const p=places[e.target.value];if(!p)return;
 [el('lat').value,el('lon').value]=p;update();
});
for(const id of ['lat','lon'])el(id).addEventListener('input',()=>{el('station').value='custom';update();});
utcField.addEventListener('input',update);el('target').addEventListener('change',update);
el('settings').addEventListener('submit',e=>e.preventDefault());
el('back').onclick=()=>state&&changeTime(state.ms-3600000);
el('fwd').onclick=()=>state&&changeTime(state.ms+3600000);
el('transit').onclick=()=>{
 if(!state)return;
 const base=STARS.find(s=>s.name===state.target); let time=state.ms;
 for(let i=0;i<3;i++){
   const error=Sky.angleHours(Sky.epochStar(base,time).ra-Sky.sidereal(time,state.lon));
   time+=error*3600000/1.00273790935;
 }
 changeTime(time);
};
function pointerAngle(e){const r=wheel.getBoundingClientRect();return Math.atan2(e.clientY-r.top-r.height/2,e.clientX-r.left-r.width/2);}
wheel.addEventListener('pointerdown',e=>{
 if(!state||drag||e.button!==0)return;
 const rect=wheel.getBoundingClientRect();
 if(Math.hypot(e.clientX-rect.left-rect.width/2,e.clientY-rect.top-rect.height/2)<12)return;
 drag={id:e.pointerId,angle:pointerAngle(e),ms:state.ms,start:state.ms};
 wheel.setPointerCapture(e.pointerId);
});
wheel.addEventListener('pointermove',e=>{
 if(!drag||e.pointerId!==drag.id||!state)return;
 const angle=pointerAngle(e),delta=Math.atan2(Math.sin(angle-drag.angle),Math.cos(angle-drag.angle));drag.angle=angle;
 drag.ms-=Math.sign(state.lat)*delta*12/Math.PI/1.00273790935*3600000;
 drag.ms=Math.max(first,Math.min(last,drag.ms));changeTime(drag.ms);
});
for(const evt of ['pointerup','pointercancel','lostpointercapture'])wheel.addEventListener(evt,e=>{if(drag?.id===e.pointerId)drag=null;});
wheel.addEventListener('keydown',e=>{
 if(!state||!['ArrowLeft','ArrowRight'].includes(e.key))return;
 e.preventDefault();changeTime(state.ms+(e.key==='ArrowLeft'?-1:1)*600000);
});
el('save').onclick=()=>{
 if(!state)return;
 const url=URL.createObjectURL(new Blob([Chart.printHTML(state)],{type:'text/html;charset=utf-8'}));
 const a=document.createElement('a');a.href=url;a.download='sidereal-wheel-'+utcText(state.ms).replace(/:/g,'-')+'.html';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
el('print').onclick=()=>{
 if(!state)return;
 const popup=window.open('','_blank');
 if(!popup){message('浏览器拦截了打印窗口。请下载独立纸样并打开打印。');return;}
 popup.document.write(Chart.printHTML(state));popup.document.close();popup.focus();
 popup.requestAnimationFrame(()=>popup.requestAnimationFrame(()=>popup.print()));
};
update();
