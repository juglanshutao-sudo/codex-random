import {street,moment,TIMES,DEFAULT,validate} from './model.mjs';
import {scene,edition,escapeXml,interior,journalEdition} from './print.mjs';
const $=s=>document.querySelector(s);
const iconPaths={bookmark:'M6 3h12v18l-6-4-6 4z',download:'M12 3v11m-4-4l4 4 4-4M4 15v5h16v-5',arrow:'M4 12h15m-6-6 6 6-6 6',shuffle:'M3 5h2c5 0 8 14 13 14h3m-4-4 4 4-4 3M3 19h2c2 0 4-3 6-6m2-3c2-3 3-5 5-5h3m-4-3 4 3-4 4',window:'M3 4h18v16H3zM12 4v16M3 11h18',close:'M6 6l12 12m0-12L6 18'};
for(const el of document.querySelectorAll('[data-icon]'))el.insertAdjacentHTML('afterbegin',`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${iconPaths[el.dataset.icon]}"/></svg>`);
const CURRENT='afterlight.current.v1', BOOKS='afterlight.library.v1';
function read(key,fallback){try{return JSON.parse(localStorage.getItem(key))??fallback;}catch{return fallback;}}
function store(key,value){try{localStorage.setItem(key,JSON.stringify(value));return true;}catch{return false;}}
function initial(){try{return validate(read(CURRENT,DEFAULT));}catch{return {...DEFAULT};}}
let state=initial(), city, previews=[], timer, mode='', navRooms=[];
const dlg=$('#dialog');
function save(){store(CURRENT,state);}
function announce(text){const visible=dlg.open?$('#feedback'):null;if(visible){visible.textContent=text;return;}$('#toast').textContent=text;clearTimeout(timer);timer=setTimeout(()=>$('#toast').textContent='',2600);}
function phaseButtons(){return TIMES.map((t,i)=>`<button class="time" data-time="${i}" aria-pressed="${state.time===i}" aria-label="${t.name} ${t.time}"><img class="thumb" src="${previews[i]}" alt=""><span><strong>${t.name}</strong><small>${t.time}</small></span><i aria-hidden="true"></i></button>`).join('');}
function mini(city,t,view='640 35 450 330'){
 const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${view}" preserveAspectRatio="xMidYMid slice">${scene(city,t,'thumb'+t)}</svg>`;
 return URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));
}
function updateStreet(resetScroll=true){
 const next=street(state.seed);city=next;navRooms=city.rooms.filter(w=>w.x-w.w/2>=0&&w.x+w.w/2<=1240);previews.forEach(URL.revokeObjectURL);previews=TIMES.map((_,i)=>mini(city,i));
 $('#streetname').textContent=city.seed;$('#seed').value=city.seed;$('#times').innerHTML=phaseButtons();
 $('#count').innerHTML=`<span class="mobile-hint">左右滑动看街景 · </span>${city.buildings.length} 栋建筑 / ${city.rooms.length} 扇窗`;
 $('#footinfo').textContent=`版号 Nº ${city.number}　·　种子生成木刻`;
 updateTime();if(resetScroll){const pan=$('#pannable');pan.scrollLeft=(pan.scrollWidth-pan.clientWidth)*.52;if(state.room)revealWindow(selectedRoom());}
}
function updateTime(){
 const i=state.time,t=TIMES[i];$('#art').innerHTML=scene(city,i,'main',true);
 $('#plate').textContent=`PLATE ${t.roman}`;$('#phasecaption').textContent=t.en;
 document.querySelectorAll('.time').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.time===i)));
 paintSelection();save();
}
$('#times').addEventListener('click',e=>{const b=e.target.closest('button[data-time]');if(b){state.time=+b.dataset.time;updateTime();}});
function newStreet(seed){const clean=seed.trim();if(!clean){announce('请写下街区种子');$('#seed').focus();return;}state={...state,seed:clean,room:''};updateStreet();}
$('#seedform').onsubmit=e=>{e.preventDefault();newStreet($('#seed').value);};
$('#shuffle').onclick=()=>{const a=['银沙','青苔','灯塔','白汐','燕桥','北岸','旧港','山影','落潮','榆木'],b=['里','街','路','巷','湾','堤'];let name;do{const n=crypto.getRandomValues(new Uint32Array(2));name=a[n[0]%a.length]+b[n[1]%b.length];}while(name===city.seed);newStreet(name);};
function shell(type,label,body){mode=type;dlg.dataset.mode=type;$('#dtype').textContent=label;$('#body').innerHTML=body+'<p id="feedback" role="status" class="dialog-message"></p>';dlg.setAttribute('aria-labelledby','dtitle');if(!dlg.open)dlg.showModal();}
$('#close').onclick=()=>dlg.close();dlg.onclick=e=>{if(e.target===dlg){const b=dlg.getBoundingClientRect();if(e.clientX<b.left||e.clientY<b.top||e.clientX>b.right||e.clientY>b.bottom)dlg.close();}};
function address(room){return `${room.number} 号 · ${room.floor} 楼 ${room.unit} 室`;}
function selectedRoom(){return city.rooms.find(w=>w.id===state.room);}
function suggestedRoom(){return navRooms.reduce((best,r)=>Math.abs(r.x-625)<Math.abs(best.x-625)?r:best);}
function revealWindow(room){
 if(!room)return;
 const pan=$('#pannable'), x=room.x*$('#art').getBoundingClientRect().width/1240;
 if(x<pan.scrollLeft+28||x>pan.scrollLeft+pan.clientWidth-28)pan.scrollLeft=x-pan.clientWidth/2;
}
function paintSelection(){
 const room=selectedRoom(), focusRoom=room||suggestedRoom();
 const old=$('#window-marker');if(old)old.remove();
 for(const g of document.querySelectorAll('#art [data-room]')){
  g.setAttribute('tabindex',g.dataset.room===focusRoom.id?'0':'-1');
  g.setAttribute('aria-pressed',String(g.dataset.room===room?.id));
 }
 $('#currentroom').textContent=room?`${address(room)}　${moment(room,state.time).name}`:'在画上选一扇窗';
 $('#readlabel').textContent=room?'住户手记':'发现一户';
 if(!room)return;
 const left=room.x-room.w/2-5, top=room.y-5, w=room.w+10,h=room.h+10;
 const d=`M${left+7} ${top}h-7v7 M${left+w-7} ${top}h7v7 M${left+w} ${top+h-7}v7h-7 M${left+7} ${top+h}h-7v-7`;
 $('#art').insertAdjacentHTML('beforeend',`<g id="window-marker" data-selected="${room.id}" pointer-events="none" fill="none" stroke-linejoin="round"><path d="${d}" stroke="#262d28" stroke-width="5"/><path d="${d}" stroke="#ffefbc" stroke-width="2.5"/><path d="M${room.x-4} ${top-6}h8l-4 5z" fill="#ffefbc" stroke="#262d28" stroke-width="1.3"/></g>`);
}
function trackWindow(room){state.room=room.id;paintSelection();revealWindow(room);save();}
function adjacentWindow(room,key){
 const horizontal=key==='ArrowRight'||key==='ArrowLeft', sign=key==='ArrowRight'||key==='ArrowDown'?1:-1;
 const forward=navRooms.map(r=>{const dx=r.x-room.x,dy=(r.y+r.h/2)-(room.y+room.h/2);return {r,a:(horizontal?dx:dy)*sign,b:Math.abs(horizontal?dy:dx)};}).filter(v=>v.a>3);
 forward.sort((l,r)=>(l.a+l.b*5)-(r.a+r.b*5));return forward[0]?.r;
}
$('#art').addEventListener('keydown',e=>{
 const g=e.target.closest('[data-room]');if(!g)return;
 if(e.key==='Enter'||e.key===' '){e.preventDefault();showRoom(g.dataset.room);return;}
 if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;
 e.preventDefault();const next=adjacentWindow(city.rooms.find(w=>w.id===g.dataset.room),e.key);
 if(next){trackWindow(next);$('#art [tabindex="0"]').focus({preventScroll:true});}
});
function showRoom(id){
 const room=city.rooms.find(w=>w.id===id)||suggestedRoom();trackWindow(room);
 const current=moment(room,state.time);
 const impressions=TIMES.map((phase,i)=>{
  const shot=moment(room,i),active=i===state.time;
  return `<li class="${active?'active':''}"><button class="impression" data-impression="${i}" aria-pressed="${active}" aria-label="在街上查看${phase.name}"><svg viewBox="0 0 304 160" aria-hidden="true">${interior(city,room,i,'pane'+i)}</svg><span class="impression-caption"><strong>${phase.name}</strong><b>${phase.time}</b><small>${shot.lit?'亮灯':'熄灯'}</small></span></button><p>${shot.story}</p></li>`;
 }).join('');
 shell('story','WINDOW JOURNAL / 四时窗记',`<h2 id="dtitle">${current.name}的窗</h2><p class="key"><i class="lit ${current.lit?'':'dark'}"></i><span>${escapeXml(city.seed)}　${address(room)}</span></p><ol class="storylines contact-sheet">${impressions}</ol><div class="actions story-actions"><button class="primary" data-action="journal">下载这户的四时窗记</button><button data-action="prev">← 上一户</button><button data-action="next">下一户 →</button></div>`);

}
$('#art').addEventListener('click',e=>{const w=e.target.closest('[data-room]');if(w)showRoom(w.dataset.room);});$('#read').onclick=()=>showRoom(state.room);
function exportView(){
 shell('export','PRINT EDITION / 组画排版',`<h2 id="dtitle">导出街景组画</h2><p>选择要收入版画的时刻，依照街上的一日排列。</p><div class="frame-list">${TIMES.map((t,i)=>`<label><input type="checkbox" value="${i}" ${state.frames.includes(i)?'checked':''}>${t.name}<small>${t.time}</small></label>`).join('')}</div><div class="export-preview" id="preview"></div><div class="export-meta" id="specs"></div><div class="actions"><button class="primary" data-action="download">下载 SVG 组画</button><button data-action="save">收入藏版</button></div>`);refreshPreview();
}
function refreshPreview(){
 const frames=state.frames;$('#preview').innerHTML=edition(city,state,'proof');
 $('#specs').textContent=`${frames.length} 联 · 1280 × ${98+505*frames.length} SVG · 含可重开设置`;
}
$('#export').onclick=exportView;
$('#body').onchange=async e=>{
 if(mode==='export'&&e.target.type==='checkbox'){
  const frames=[...document.querySelectorAll('.frame-list :checked')].map(c=>+c.value);
  if(!frames.length){e.target.checked=true;announce('至少保留一个时刻');return;}
  state.frames=frames;save();refreshPreview();$('#feedback').textContent='';
 }else if(e.target.id==='file'){
  try{const f=e.target.files[0];if(!f)return;if(f.size>18*1024*1024)throw Error();const xml=new DOMParser().parseFromString(await f.text(),'image/svg+xml');if(xml.documentElement.localName!=='svg'||xml.querySelector('parsererror'))throw Error();const data=JSON.parse(xml.querySelector('metadata#afterlight-edition').textContent);const valid=validate(data);state=valid;updateStreet();if(data.kind==='window-journal'&&valid.room){showRoom(valid.room);announce('已重开这户的四时窗记');}else{dlg.close();announce('已重开版画设置');}}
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
 if(b.hasAttribute('data-impression')){const next=+b.dataset.impression;state.time=next;updateTime();showRoom(state.room);$(`.impression[data-impression="${next}"]`).focus({preventScroll:true});return;}
 if(b.hasAttribute('data-open')){const selected=books()[+b.dataset.open];if(selected){state=selected;updateStreet();dlg.close();announce('已重开藏版');}return;}
 switch(b.dataset.action){
 case 'prev':case 'next':{const i=navRooms.findIndex(w=>w.id===state.room);showRoom(navRooms[(i+(b.dataset.action==='next'?1:-1)+navRooms.length)%navRooms.length].id);break;}
 case 'download':case 'journal':{
  const journal=b.dataset.action==='journal', room=selectedRoom();
  const svg=journal?journalEdition(city,state,room):edition(city,state);
  const url=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));
  const a=document.createElement('a');a.href=url;
  const suffix=journal?`${room.number}号-${room.floor}楼${room.unit}室-窗记`:`${state.frames.length}联`;
  a.download=`窗后城-${city.seed.replace(/[\\/:*?"<>|]/g,'_')}-${suffix}.svg`;
  a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);announce(journal?'四时窗记已生成':'SVG 组画已生成');break;
 }
 case 'save':{const saved=books();if(!saved.some(v=>JSON.stringify(v)===JSON.stringify(state)))saved.unshift({...state,frames:[...state.frames]});if(!store(BOOKS,saved)){announce('浏览器无法写入，请下载 SVG 保存。');break;}if(mode==='library')libraryView();announce('已收入本机藏版');break;}
 }
};
updateStreet();
