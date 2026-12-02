import {street,moment,TIMES,DEFAULT,validate} from './model.mjs';
import {scene,edition,escapeXml} from './print.mjs';
const $=s=>document.querySelector(s);
const iconPaths={bookmark:'M6 3h12v18l-6-4-6 4z',download:'M12 3v11m-4-4l4 4 4-4M4 15v5h16v-5',arrow:'M4 12h15m-6-6 6 6-6 6',shuffle:'M3 5h2c5 0 8 14 13 14h3m-4-4 4 4-4 3M3 19h2c2 0 4-3 6-6m2-3c2-3 3-5 5-5h3m-4-3 4 3-4 4',window:'M3 4h18v16H3zM12 4v16M3 11h18',close:'M6 6l12 12m0-12L6 18'};
for(const el of document.querySelectorAll('[data-icon]'))el.insertAdjacentHTML('afterbegin',`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${iconPaths[el.dataset.icon]}"/></svg>`);
const CURRENT='afterlight.current.v1', BOOKS='afterlight.library.v1';
function read(key,fallback){try{return JSON.parse(localStorage.getItem(key))??fallback;}catch{return fallback;}}
function store(key,value){try{localStorage.setItem(key,JSON.stringify(value));return true;}catch{return false;}}
function initial(){try{return validate(read(CURRENT,DEFAULT));}catch{return {...DEFAULT};}}
let state=initial(), city, previews=[], timer, mode='';
const dlg=$('#dialog');
function save(){store(CURRENT,state);}
function announce(text){const visible=dlg.open?$('#feedback'):null;if(visible){visible.textContent=text;return;}$('#toast').textContent=text;clearTimeout(timer);timer=setTimeout(()=>$('#toast').textContent='',2600);}
function phaseButtons(){return TIMES.map((t,i)=>`<button class="time" data-time="${i}" aria-pressed="${state.time===i}" aria-label="${t.name} ${t.time}"><img class="thumb" src="${previews[i]}" alt=""><span><strong>${t.name}</strong><small>${t.time}</small></span><i aria-hidden="true"></i></button>`).join('');}
function mini(city,t,view='640 35 450 330'){
 const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${view}" preserveAspectRatio="xMidYMid slice">${scene(city,t,'thumb'+t)}</svg>`;
 return URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));
}
function updateStreet(resetScroll=true){
 const next=street(state.seed);city=next;previews.forEach(URL.revokeObjectURL);previews=TIMES.map((_,i)=>mini(city,i));
 $('#streetname').textContent=city.seed;$('#seed').value=city.seed;$('#times').innerHTML=phaseButtons();
 $('#count').innerHTML=`<span class="mobile-hint">左右滑动看街景 · </span>${city.buildings.length} 栋建筑 / ${city.rooms.length} 扇窗`;
 $('#footinfo').textContent=`版号 Nº ${city.number}　·　种子生成木刻`;
 updateTime();if(resetScroll){const pan=$('#pannable');pan.scrollLeft=(pan.scrollWidth-pan.clientWidth)*.52;}
}
function updateTime(){
 const i=state.time,t=TIMES[i];$('#art').innerHTML=scene(city,i,'main',true);
 $('#plate').textContent=`PLATE ${t.roman}`;$('#phasecaption').textContent=t.en;
 document.querySelectorAll('.time').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.time===i)));
 save();
}
$('#times').addEventListener('click',e=>{const b=e.target.closest('button[data-time]');if(b){state.time=+b.dataset.time;updateTime();}});
function newStreet(seed){const clean=seed.trim();if(!clean){announce('请写下街区种子');$('#seed').focus();return;}state={...state,seed:clean,room:''};updateStreet();}
$('#seedform').onsubmit=e=>{e.preventDefault();newStreet($('#seed').value);};
$('#shuffle').onclick=()=>{const a=['银沙','青苔','灯塔','白汐','燕桥','北岸','旧港','山影','落潮','榆木'],b=['里','街','路','巷','湾','堤'];let name;do{const n=crypto.getRandomValues(new Uint32Array(2));name=a[n[0]%a.length]+b[n[1]%b.length];}while(name===city.seed);newStreet(name);};
function shell(type,label,body){mode=type;$('#dtype').textContent=label;$('#body').innerHTML=body+'<p id="feedback" role="status" class="dialog-message"></p>';dlg.setAttribute('aria-labelledby','dtitle');if(!dlg.open)dlg.showModal();}
$('#close').onclick=()=>dlg.close();dlg.onclick=e=>{if(e.target===dlg){const b=dlg.getBoundingClientRect();if(e.clientX<b.left||e.clientY<b.top||e.clientX>b.right||e.clientY>b.bottom)dlg.close();}};
function showRoom(id){
 const room=city.rooms.find(w=>w.id===id)||city.rooms.find(w=>w.x>560)||city.rooms[0];state.room=room.id;save();
 const t=moment(room,state.time);
 shell('story','WINDOW JOURNAL / 住户手记',`<h2 id="dtitle">${t.name}的窗</h2><p class="key"><i class="lit ${t.lit?'':'dark'}"></i>${room.number} 号 · ${room.floor} 楼 ${room.unit} 室　${TIMES[state.time].name}${t.lit?'亮灯':'熄灯'}</p><ol class="storylines">${TIMES.map((v,i)=>`<li class="${i===state.time?'active':''}"><b>${v.time}</b><span>${moment(room,i).story}</span></li>`).join('')}</ol><div class="actions"><button data-action="prev">← 上一户</button><button data-action="next">下一户 →</button></div>`);
}
$('#art').addEventListener('click',e=>{const w=e.target.closest('[data-room]');if(w)showRoom(w.dataset.room);});$('#read').onclick=()=>showRoom(state.room);
function exportView(){
 shell('export','PRINT EDITION / 组画排版',`<h2 id="dtitle">导出街景组画</h2><p>选择要收入版画的时刻，依照街上的一日排列。</p><div class="frame-list">${TIMES.map((t,i)=>`<label><input type="checkbox" value="${i}" ${state.frames.includes(i)?'checked':''}>${t.name}<small>${t.time}</small></label>`).join('')}</div><div class="export-preview" id="preview"></div><div class="export-meta" id="specs"></div><div class="actions"><button class="primary" data-action="download">下载 SVG 组画</button><button data-action="save">收入藏版</button></div>`);refreshPreview();
}
function refreshPreview(){
 const frames=state.frames;$('#preview').style.flexDirection='column';$('#preview').style.maxHeight='236px';$('#preview').innerHTML=frames.map(i=>`<svg width="100%" height="${Math.floor(227/frames.length)}" viewBox="0 0 1240 440" preserveAspectRatio="none" aria-label="${TIMES[i].name}">${scene(city,i,'preview'+i)}</svg>`).join('');
 $('#specs').textContent=`${frames.length} 联 · 1280 × ${98+505*frames.length} SVG · 含可重开设置`;
}
$('#export').onclick=exportView;
$('#body').onchange=async e=>{
 if(mode==='export'&&e.target.type==='checkbox'){
  const frames=[...document.querySelectorAll('.frame-list :checked')].map(c=>+c.value);
  if(!frames.length){e.target.checked=true;announce('至少保留一个时刻');return;}
  state.frames=frames;save();refreshPreview();$('#feedback').textContent='';
 }else if(e.target.id==='file'){
  try{const f=e.target.files[0];if(!f)return;if(f.size>18*1024*1024)throw Error();const xml=new DOMParser().parseFromString(await f.text(),'image/svg+xml');if(xml.documentElement.localName!=='svg'||xml.querySelector('parsererror'))throw Error();const data=JSON.parse(xml.querySelector('metadata#afterlight-edition').textContent);const valid=validate(data);state=valid;updateStreet();dlg.close();announce('已重开版画设置');}
  catch{announce('无法读取此版画，请选择本工作室导出的 SVG。');e.target.value='';}
 }
};
function books(){const values=read(BOOKS,[]);if(!Array.isArray(values))return [];return values.flatMap(v=>{try{return [validate(v)];}catch{return [];}});}
function libraryView(){
 const current=books();shell('library','PRINT ARCHIVE / 本机收藏',`<h2 id="dtitle">我的藏版</h2><p>收藏街名、时刻与组画设置，也可以重开导出的 SVG。</p>${current.length?current.map((b,i)=>`<div class="book"><div><strong>${escapeXml(b.seed)}</strong><small>${TIMES[b.time].name} · ${b.frames.length} 联版画</small></div><button class="outline" data-open="${i}">重开</button></div>`).join(''):'<p>这里还没有藏版。</p>'}<div class="actions"><button class="primary" data-action="save">收藏当前版画</button><input id="file" type="file" accept="image/svg+xml,.svg"><label class="file-label" for="file">打开 SVG 组画</label></div>`);
}
$('#library').onclick=libraryView;
$('#body').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.hasAttribute('data-open')){const selected=books()[+b.dataset.open];if(selected){state=selected;updateStreet();dlg.close();announce('已重开藏版');}return;}
 switch(b.dataset.action){
 case 'prev':case 'next':{const i=city.rooms.findIndex(w=>w.id===state.room);showRoom(city.rooms[(i+(b.dataset.action==='next'?1:-1)+city.rooms.length)%city.rooms.length].id);break;}
 case 'download':{const svg=edition(city,state),url=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));const a=document.createElement('a');a.href=url;a.download=`窗后城-${city.seed.replace(/[\\/:*?"<>|]/g,'_')}-${state.frames.length}联.svg`;a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);announce('SVG 组画已生成');break;}
 case 'save':{const saved=books();if(!saved.some(v=>JSON.stringify(v)===JSON.stringify(state)))saved.unshift({...state,frames:[...state.frames]});if(!store(BOOKS,saved)){announce('浏览器无法写入，请下载 SVG 保存。');break;}if(mode==='library')libraryView();announce('已收入本机藏版');break;}
 }
};
updateStreet();
