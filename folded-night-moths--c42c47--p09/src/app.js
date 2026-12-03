'use strict';
const $=id=>document.getElementById(id), plates=JSON.parse($('platesData').textContent);
let page=0, wet=false, atPress=false, cursor=[.35,.49];
const key='fold-press-specimen-v1';
function blank(){return {version:2,dots:[],title:'',note:'',pressure:75,angle:0,seed:Math.floor(Math.random()*99999)+1,phase:'open'};}
let card=blank();
try{card=Paper.decode(JSON.parse(localStorage.getItem(key)))||card;}catch{}
function save(){try{localStorage.setItem(key,JSON.stringify(card));}catch{}}
function showPlate(i,original=false){
  page=i;wet=original;const p=plates[i];$('plate').src='assets/'+(i+1)+(wet?'-wet.webp':'-print.webp');$('plate').alt=p.name+'。'+(wet?'左半纸上的湿墨。':p.field);
  $('plateNo').textContent='FIELD PLATE　/　0'+(i+1);$('stageLabel').textContent=wet?'01　落墨前样':'02　揭纸成印';
  for(const id of ['time','site','name','note','field','ink'])$(id).textContent=p[id];
  $('english').textContent=p.sub;$('reveal').textContent=wet?'揭开看转印　↗':'查看左页原墨　↙';
  for(const [j,b] of [...$('thumbs').children].entries())b.setAttribute('aria-current',String(j===i));
}
plates.forEach((p,i)=>{const b=document.createElement('button'),im=document.createElement('img'),s=document.createElement('span');im.alt='';im.src='assets/'+(i+1)+'-print.webp';s.textContent=p.name;b.append(im,s);b.setAttribute('aria-label','图版 '+(i+1)+'　'+p.name);b.onclick=()=>showPlate(i);$('thumbs').append(b);});
$('reveal').onclick=()=>showPlate(page,!wet);
function tab(press){atPress=press;$('reader').hidden=press;$('workshop').hidden=!press;$('readTab').setAttribute('aria-pressed',String(!press));$('tryTab').setAttribute('aria-pressed',String(press));if(press)refresh();}
$('readTab').onclick=()=>tab(false);$('tryTab').onclick=()=>tab(true);
document.addEventListener('keydown',e=>{if(atPress||e.altKey||e.metaKey||e.ctrlKey)return;if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();showPlate((page+(e.key==='ArrowRight'?1:5))%6);}});
const sheet=$('sheet'),ctx=sheet.getContext('2d'),W=sheet.width,H=sheet.height;
let sourceCache={};
function sourceGrid(w,h){
 const id=JSON.stringify([card.dots,card.seed,card.legacy,w,h]);
 if(sourceCache.id!==id)sourceCache={id,wet:Paper.wetField(card,w,h)};
 return sourceCache.wet;
}
function drawInk(target,showTransfer,showCursor=false){
 const old=card.legacy,exactOld=old&&card.dots.length===old.dots.length&&(!showTransfer||card.angle===old.angle);
 const w=exactOld?360:600,h=exactOld?240:400,pressure=showTransfer?card.pressure/100:0;
 const field=exactOld?Press.render(old.dots,pressure,card.seed,w,h):Paper.press(sourceGrid(w,h),w,h,card.angle,pressure,card.seed).field;
 const temp=document.createElement('canvas');temp.width=w;temp.height=h;
 const c=temp.getContext('2d'),im=c.createImageData(w,h);
 for(let i=0;i<field.length;i++){const n=i*4;im.data[n]=59;im.data[n+1]=50;im.data[n+2]=42;im.data[n+3]=255*(1-Math.exp(-4.3*field[i]/4095));}
 c.putImageData(im,0,0);target.save();target.translate(W/2,H/2);target.rotate(card.angle*Math.PI/180);
 target.strokeStyle='#9a9783';target.lineWidth=1;target.setLineDash([3,6]);target.beginPath();target.moveTo(0,-H);target.lineTo(0,H);target.stroke();target.restore();
 target.save();target.translate(W/2,H/2);if(exactOld)target.rotate(old.angle*Math.PI/180);target.drawImage(temp,-W/2,-H/2,W,H);target.restore();
 if(showCursor){const x=cursor[0]*W,y=cursor[1]*H;target.strokeStyle='#953d22';target.lineWidth=1.5;target.beginPath();target.arc(x,y,8,0,Math.PI*2);target.moveTo(x-13,y);target.lineTo(x+13,y);target.moveTo(x,y-13);target.lineTo(x,y+13);target.stroke();}
}
function render(){
 ctx.fillStyle='#f9f6eb';ctx.fillRect(0,0,W,H);
 if(card.phase==='closed'){
   ctx.fillStyle='#dfd9c6';ctx.fillRect(W*.2,H*.09,W*.6,H*.78);ctx.strokeStyle='#87846f';ctx.strokeRect(W*.2,H*.09,W*.6,H*.78);ctx.fillStyle='#5a594b';ctx.textAlign='center';ctx.font='18px serif';ctx.fillText('折纸已合　·　等待揭开',W/2,H/2);ctx.textAlign='start';
 }else drawInk(ctx,card.phase==='shown',document.activeElement===sheet&&card.phase==='open'&&card.dots.length<3);
}
function refresh(){
 const open=card.phase==='open',closed=card.phase==='closed',n=card.dots.length;
 $('workState').textContent=open?'01　滴墨':closed?'02　按压':'03　揭纸';$('count').textContent=n+' / 3 滴';
 $('instruction').textContent=open?(n<3?'先在虚线左侧点三处，按压后揭开。你可以把自己的墨迹与手记收入封底。方向键移位，空格落墨。':'三滴已齐。选好压力与折角，合纸按压。'):closed?'墨正在纸纹之间转移。揭开看两边各留下了什么。':'给墨迹取一个名字，记下所见，再把它印进自己的第八页。';
 $('force').value=card.pressure;$('angle').value=card.angle;$('forceOut').textContent=card.pressure+'%';$('angleOut').textContent=card.angle+'°';
 $('force').disabled=!open;$('angle').disabled=!open;$('act').disabled=open&&n!==3;
 $('act').textContent=open?'合纸按压　↓':closed?'揭开纸面　↗':'回看原墨　↙';$('png').disabled=card.phase!=='shown';$('recipe').disabled=!n;
 $('personal').hidden=card.phase!=='shown';$('myTitle').value=card.title;$('myNote').value=card.note;
 render();
}
function drop(dot){
 if(card.phase!=='open'||card.dots.length>=3)return;
 const u=Press.fromSheet(dot[0]*W,dot[1]*H,card.angle,W,H)[0];
 if(u>0||dot[0]<.045||dot[0]>.95||dot[1]<.065||dot[1]>.935){$('notice').textContent='请把墨滴放在虚线左侧，离纸边稍远一些。';return;}
 card.dots.push(dot.map(x=>Math.round(x*1000)/1000));$('notice').textContent='';save();refresh();
}
sheet.onclick=e=>{if(e.detail===0)return;const r=sheet.getBoundingClientRect(),x=(e.clientX-r.left)*W/r.width,y=(e.clientY-r.top)*H/r.height;drop([x/W,y/H]);};
sheet.onfocus=render;sheet.onblur=render;sheet.onkeydown=e=>{if(card.phase!=='open'||card.dots.length>=3)return;
 const a={ArrowLeft:[-.035,0],ArrowRight:[.035,0],ArrowUp:[0,-.055],ArrowDown:[0,.055]}[e.key];
 if(a){e.preventDefault();cursor=[Math.min(.62,Math.max(.05,cursor[0]+a[0])),Math.min(.87,Math.max(.13,cursor[1]+a[1]))];render();}
 if([' ','Enter'].includes(e.key)){e.preventDefault();drop([...cursor]);}
};
for(const [id,k] of [['force','pressure'],['angle','angle']])$(id).oninput=()=>{card[k]=Number($(id).value);save();refresh();};
$('act').onclick=()=>{card.phase=card.phase==='open'?'closed':card.phase==='closed'?'shown':'open';$('notice').textContent='';save();refresh();};
$('reset').onclick=()=>{card=blank();cursor=[.35,.49];$('notice').textContent='已换一张白纸。';save();refresh();};
function download(url,name){const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();}
$('recipe').onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(card,null,2)],{type:'application/json'}));download(u,'fold-card-'+card.seed+'.json');setTimeout(()=>URL.revokeObjectURL(u),1000);};
$('load').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{if(f.size>10000)throw Error();const s=Paper.decode(JSON.parse(await f.text()));if(!s)throw Error();card=s;save();refresh();$('notice').textContent='已按参数恢复。';}catch{$('notice').textContent='这份参数无法读取。当前试样仍可继续。';}e.target.value='';};
$('png').onclick=()=>{const c=document.createElement('canvas');c.width=1200;c.height=990;const t=c.getContext('2d');t.scale(2,2);t.fillStyle='#f9f6eb';t.fillRect(0,0,600,495);t.fillStyle='#934024';t.font='15px monospace';t.fillText('FOLD PRESS   /   FIELD CARD 07',26,30);t.save();t.translate(0,43);drawInk(t,true);t.restore();t.fillStyle='#2e3026';t.font='14px sans-serif';t.fillText('见闻卡　纸纹 '+card.seed+'　/　压力 '+card.pressure+'%　/　折轴 '+card.angle+'°',26,452);t.font='11px monospace';t.fillText('DROPS  '+card.dots.map(d=>d.join(',')).join('   /   '),27,477);download(c.toDataURL('image/png'),'fold-card-'+card.seed+'.png');};
showPlate(0);
