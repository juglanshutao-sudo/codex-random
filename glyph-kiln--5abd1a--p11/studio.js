'use strict';
const $=id=>document.getElementById(id);
const K=globalThis.Kiln;
const storageKey='glyph-kiln:recipe:v1';
let recipe=K.clone(K.presets[0]), plate=0, activePreset=0;
let storageIssue='';
try {
  const saved=localStorage.getItem(storageKey);
  if(saved) {
    recipe=K.validate(JSON.parse(saved));
    activePreset=K.presets.findIndex(p=>JSON.stringify(K.validate(p))===JSON.stringify(recipe));
  }
} catch { storageIssue='Local draft is unavailable. Export SVG to keep your print.'; }
function notify(message='',error=false) {
  $('notice').textContent=message;
  $('notice').classList.toggle('error',error);
}
function save(message='') {
  try {localStorage.setItem(storageKey,JSON.stringify(recipe));storageIssue='';}
  catch {storageIssue='Local save unavailable. Export SVG to keep this print.';}
  notify([message,storageIssue].filter(Boolean).join(' '),!!storageIssue);
}
function option(text,value){const o=document.createElement('option');o.value=value;o.textContent=text;return o;}
const presetSelect=$('preset');
K.presets.forEach((p,i)=>presetSelect.add(option(p.title,i)));
const custom=option('Edited print',-1);custom.disabled=true;presetSelect.add(custom);
presetSelect.onchange=()=>{activePreset=Number(presetSelect.value);recipe=K.clone(K.presets[activePreset]);plate=0;draw(true);save('Edition loaded.');};
function button(text,click,parent){
  const b=document.createElement('button');b.type='button';b.textContent=text;b.addEventListener('click',click);parent.append(b);return b;
}
function edited(){activePreset=-1;draw();save();}
for(let i=0;i<=4;i++){
  const b=button(i,()=>{recipe.depth=i;edited();},$('passes'));b.dataset.pass=i;
}
Object.entries(K.palettes).forEach(([id,p])=>{
  const b=button('',()=>{recipe.palette=id;edited();},$('palettes'));b.dataset.palette=id;
  const colors=document.createElement('span');colors.className='swatches';colors.setAttribute('aria-hidden','true');
  for(const color of p.colors){const i=document.createElement('i');i.style.background=color;colors.append(i);}
  b.append(colors,document.createTextNode(p.name));
});
['Composite','01','02','03'].forEach((name,i)=>{
  const b=button('',()=>{plate=i;previewPlate();},$('plateChoices'));b.dataset.plate=i;
  if(i){const dot=document.createElement('i');dot.className='chip';b.append(dot);b.setAttribute('aria-label','Preview ink '+i);}
  b.append(document.createTextNode(name));
});
const names=['Arc','Stripe','Quarter','Step'];
[...K.alphabet].forEach((a,i)=>{
 const label=document.createElement('label');label.textContent=a;
 const input=document.createElement('input');input.id='rule'+a;input.setAttribute('aria-label','Rule '+a);input.spellcheck=false;input.autocomplete='off';label.append(input);$('rules').append(label);
 const el=document.createElement('div');el.className='glyph';el.innerHTML='<svg viewBox="0 0 64 64" aria-hidden="true"><path fill="#3c3f34" d="'+K.marks[a]+'"/></svg><div><b>'+a+'</b><span>'+names[i]+'</span></div>';$('glyphs').append(el);
});
// Thumbnails use the exact same knockout paths as the scalable output.
const thumbPaths=Object.fromEntries([...K.alphabet].map(a=>[a,[
 new Path2D(K.square+' '+K.marks[a]),new Path2D(K.marks[a])
]]));
for(let i=1;i<=3;i++){
 const b=button('',()=>downloadPrint(i),$('films'));b.dataset.film=i;
 b.setAttribute('aria-label','Download black film for ink '+i);
 const canvas=document.createElement('canvas');canvas.width=160;canvas.height=80;canvas.setAttribute('aria-hidden','true');
 const caption=document.createElement('span');caption.textContent='Ink 0'+i+' ↓';
 b.append(canvas,caption);
}
function thumbnails() {
 const {side,tiles}=K.compile(recipe);
 for(const b of $('films').children){
   const film=Number(b.dataset.film)-1, canvas=b.querySelector('canvas'),ctx=canvas.getContext('2d');
   ctx.resetTransform();ctx.clearRect(0,0,canvas.width,canvas.height);ctx.fillStyle='#252622';
   const unit=canvas.width/(4*side);
   for(const t of tiles){
     if(t.bg!==film && t.fg!==film)continue;
     ctx.save();ctx.translate(t.x*unit,t.y*unit);ctx.scale(t.size*unit/64,t.size*unit/64);
     ctx.translate(32,32);ctx.rotate(t.rotation*Math.PI/2);ctx.translate(-32,-32);
     ctx.fill(thumbPaths[t.mark][t.fg===film?1:0],'evenodd');ctx.restore();
   }
 }
}
function previewPlate(){
 const colors=K.palettes[recipe.palette].colors;
 for(const b of $('plateChoices').children){
   const i=Number(b.dataset.plate);b.setAttribute('aria-pressed',String(i===plate));
   if(i){b.querySelector('i').style.background=colors[i-1];$('sheet').querySelector('#ink-'+i).style.display=(plate===0||plate===i)?'':'none';}
 }
}
function draw(syncDraft=false){
 $('sheet').innerHTML=K.render(recipe);previewPlate();thumbnails();
 presetSelect.value=activePreset;$('seed').value=recipe.seed;
 for(const b of $('passes').children)b.setAttribute('aria-pressed',String(Number(b.dataset.pass)===recipe.depth));
 for(const b of $('palettes').children)b.setAttribute('aria-pressed',String(b.dataset.palette===recipe.palette));
 if(!syncDraft)return;
 $('printTitle').value=recipe.title;$('axiom').value=recipe.axiom;
 for(const a of K.alphabet)$('rule'+a).value=recipe.rules[a];
}
$('seed').onchange=()=>{
 const value=$('seed').valueAsNumber;
 try {const next=K.validate({...recipe,seed:value});recipe=next;edited();}
 catch(e){notify(e.message,true);}
};
$('shuffleSeed').onclick=()=>{const n=new Uint32Array(1);crypto.getRandomValues(n);recipe.seed=(recipe.seed+1+n[0]%999999)%1000000;edited();};
function tab(grammar){
 $('grammarTab').setAttribute('aria-pressed',String(grammar));$('composeTab').setAttribute('aria-pressed',String(!grammar));
 $('composePanel').hidden=grammar;$('grammarPanel').hidden=!grammar;notify(storageIssue);
}
$('grammarTab').onclick=()=>tab(true);$('composeTab').onclick=()=>tab(false);
$('grammarPanel').onsubmit=e=>{
 e.preventDefault();
 try{
   const rules=Object.fromEntries([...K.alphabet].map(a=>[a,$('rule'+a).value]));
   recipe=K.validate({...recipe,title:$('printTitle').value,axiom:$('axiom').value,rules});activePreset=-1;draw(true);save('Rules applied.');
 }catch(error){notify(error.message,true);}
};
function downloadPrint(film=0){
 const blob=new Blob([K.render(recipe,film)],{type:'image/svg+xml'}), url=URL.createObjectURL(blob);
 const slug=recipe.title.toLowerCase().replace(/[^a-z0-9]+/gi,'-').replace(/^-|-$/g,'').slice(0,40)||'glyph-kiln';
 const a=document.createElement('a');a.href=url;a.download=slug+'-'+recipe.seed+(film?'-ink-'+film:'')+'.svg';a.click();
 setTimeout(()=>URL.revokeObjectURL(url),1000);
 notify(film?'Black film for ink '+film+' exported.':'Layered SVG exported with its editable recipe.');
}
$('exportBtn').onclick=()=>downloadPrint();
$('open').onclick=()=>$('file').click();
$('file').onchange=async()=>{
 const f=$('file').files[0];if(!f)return;
 try{
   if(f.size>8*1024*1024)throw Error('Choose a recipe or print smaller than 8 MB.');
   const text=await f.text();let data=text;
   if(text.trimStart().startsWith('<')){
     const xml=new DOMParser().parseFromString(text,'image/svg+xml');
     const node=xml.querySelector('metadata[id="glyph-kiln-recipe"]');
     if(xml.querySelector('parsererror')||xml.documentElement.localName!=='svg'||!node)throw Error('This SVG has no readable Glyph Kiln recipe.');
     data=node.textContent;
   }
   let parsed;try{parsed=JSON.parse(data);}catch{throw Error('The recipe is not valid JSON.');}
   const next=K.validate(parsed);recipe=next;activePreset=-1;plate=0;draw(true);save('Print reopened. Its rules are editable.');
 }catch(e){notify(e.message,true);}
 finally{$('file').value='';}
};
draw(true);notify(storageIssue,!!storageIssue);
