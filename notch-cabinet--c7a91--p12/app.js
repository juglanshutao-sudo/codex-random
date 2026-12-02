'use strict';
const $=id=>document.getElementById(id);
const paths={
 folder:'M2 7h6l2 2h10l-2 9H2z M2 7V5h6l2 2h8v2',save:'M3 3h13l3 3v13H3z M6 3v6h9V3 M6 19v-7h10v7',
 export:'M11 14V2m-4 4 4-4 4 4 M4 11v7h14v-7',edit:'m3 15-1 4 4-1L17 7l-3-3z M12 6l3 3',
 grid:'M3 3h15v15H3z M8 3v15m5-15v15M3 8h15M3 13h15',undo:'M8 4 3 9l5 5 M3 9h9a5 5 0 0 1 0 10',
 redo:'m13 4 5 5-5 5 M18 9h-9a5 5 0 0 0 0 10',plate:'M3 3h15v15H3z M6 7h9M6 10h4v4H6zm7 0h2v4h-2z',
 rotate:'M4 8a7 7 0 1 1 0 6 M4 3v5h5',invert:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0z M10.5 3v15 M11 5h3m-3 3h5m-5 3h6m-6 3h5',
 more:'M4 10.5h1m5 0h1m5 0h1',pointer:'M4 2l12 10-6 .5-2.5 5z'
};
document.querySelectorAll('[data-icon]').forEach(el=>{
 el.innerHTML='<svg class="ico" aria-hidden="true" viewBox="0 0 21 21"><path d="'+paths[el.dataset.icon]+'"/></svg>';
});
const storageKey='notch-cabinet-project-v1';
let paper=Cabinet.starter(), initialNotice='';
try {const saved=localStorage.getItem(storageKey);if(saved)paper=Cabinet.validate(JSON.parse(saved));}
catch {initialNotice='The local draft could not be opened. The starter plate is ready.';}
let audit=null, auditKey='';
let undo=[], redo=[], focusIndex=0, cacheKey='', pairs=[], timer, storageNotice='';
const active=()=>paper.tiles.find(tile=>tile.id===paper.selected);
const selectedIndex=()=>paper.tiles.findIndex(tile=>tile.id===paper.selected);
function status(message){clearTimeout(timer);$('status').textContent=message;timer=setTimeout(()=>$('status').textContent='',5500);}
function persist(){try{localStorage.setItem(storageKey,JSON.stringify(paper));}catch{if(!storageNotice){storageNotice='Local storage is unavailable. Use Save to keep this project.';status(storageNotice);}}}
function edit(fn){undo.push(JSON.stringify(paper));if(undo.length>60)undo.shift();redo=[];fn();refresh();persist();}
function view(fn){fn();refresh();persist();}
function history(from,to){
 if(!from.length)return;
 to.push(JSON.stringify(paper));paper=JSON.parse(from.pop());refresh();persist();
}
function pct(score){return (100*score).toFixed(2).replace(/\.?0+$/,'')+'%';}
function pairCount(n){return n+' '+(n===1?'pair':'pairs');}
function drawMatrix(){
 const codes=paper.tiles.map((_,i)=>Plate.code(i));
 const current=paper.pair?pairs.find(p=>paper.pair.includes(paper.tiles[p.i].id)&&paper.pair.includes(paper.tiles[p.j].id)):pairs[0];
 const els=paper.tiles.map((a,i)=>'<tr><th scope="row" title="'+Plate.esc(a.name)+'">'+codes[i]+'</th>'+paper.tiles.map((b,j)=>{
   if(i===j)return '<td class="diag">·</td>';
   const p=pairs.find(p=>p.i===Math.min(i,j)&&p.j===Math.max(i,j));
   const caption=a.name+' and '+b.name+', '+pct(p.score)+' distance';
   const cls=(p===current?'chosen ':p.units===0?'collision ':i>j?'faint ':'');
   return '<td><button class="'+cls+'" aria-label="'+Plate.esc(caption)+'" aria-pressed="'+(p===current)+'" title="'+Plate.esc(caption)+'" data-pair="'+p.i+','+p.j+'">'+Math.round(100*p.score)+'%</button></td>';
 }).join('')+'</tr>').join('');
 $('matrix').innerHTML='<table class="matrix" aria-label="Pair distances, rounded percentages"><thead><tr><th></th>'+codes.map(c=>'<th scope="col">'+c+'</th>').join('')+'</tr></thead><tbody>'+els+'</tbody></table>';
 const l=paper.tiles[current.i],r=paper.tiles[current.j],den=(8/paper.scale)**2;
 const difference=current.a.sums.map((v,i)=>Math.abs(v-current.b.sums[i]));
 function sample(values,caption,diff){
   const cells=values.map((v,i)=>{
     const end=diff?[171,67,38]:[36,43,33],bg=[255,254,247];
     const color=end.map((c,k)=>Math.round(bg[k]+(c-bg[k])*v/den));
     return '<rect x="'+(i%paper.scale)+'" y="'+Math.floor(i/paper.scale)+'" width="1" height="1" fill="rgb('+color.join(',')+')"/>';
   }).join('');
   return '<figure><svg viewBox="0 0 '+paper.scale+' '+paper.scale+'" role="img" aria-label="'+Plate.esc(caption)+' at '+paper.scale+' pixels per edge" shape-rendering="crispEdges">'+cells+'</svg><figcaption>'+Plate.esc(caption)+'</figcaption></figure>';
 }
 const a=current.a,b=current.b;
 $('witness').innerHTML='<div class="witnessscore">'+pct(current.score)+' <small>'+(current.units?'distance':'· identical samples')+'</small></div><p class="witnessmeta">A shift (+'+a.dx+', +'+a.dy+') · B '+(90*b.turn)+'° clockwise, shift (+'+b.dx+', +'+b.dy+')</p><div class="samplegroup">'+sample(a.sums,Plate.code(current.i)+' '+l.name,false)+sample(b.sums,Plate.code(current.j)+' '+r.name,false)+sample(difference,'Coverage difference',true)+'</div>';
}
function refresh(){
 const t=active(), idx=selectedIndex(), occupied=t.rows.join('').split('1').length-1;
 $('plate-title').textContent=paper.title;$('plate-count').textContent=paper.tiles.length+' specimens · '+pairCount(paper.tiles.length*(paper.tiles.length-1)/2);
 $('specimen-code').textContent=Plate.code(idx);$('specimen').innerHTML=paper.tiles.map(t=>'<option value="'+Plate.esc(t.id)+'">'+Plate.esc(t.name)+'</option>').join('');$('specimen').value=t.id;
 $('ink').textContent=pct(occupied/64);$('undo').disabled=!undo.length;$('redo').disabled=!redo.length;
 $('add').disabled=$('duplicate').disabled=paper.tiles.length>=Cabinet.LIMIT;$('remove').disabled=paper.tiles.length<=2;
 $('earlier').disabled=idx===0;$('later').disabled=idx===paper.tiles.length-1;
 $('cells').innerHTML=t.rows.flatMap((row,y)=>[...row].map((v,x)=>'<button aria-label="Row '+(y+1)+', column '+(x+1)+'" aria-pressed="'+(v==='1')+'" tabindex="'+(focusIndex===y*8+x?0:-1)+'" class="'+(v==='1'?'on':'')+'" data-cell="'+(8*y+x)+'"></button>')).join('');
 $('sheet').innerHTML=Plate.plate(paper,true);
 $('rotate').checked=paper.rotate;$('shift').checked=paper.shift;$('scale').value=String(paper.scale);
 const key=JSON.stringify([paper.tiles.map(t=>t.rows),paper.scale,paper.rotate,paper.shift]);
 if(cacheKey!==key){pairs=Notch.collection(paper.tiles,paper.scale,paper.rotate,paper.shift);cacheKey=key;}
 $('pair-count').textContent=pairCount(pairs.length);drawMatrix();
 const currentAuditKey=JSON.stringify([paper.title,paper.tiles,paper.rotate,paper.shift]);
 if(currentAuditKey!==auditKey){auditKey=currentAuditKey;audit=null;$('audit-results').hidden=true;$('run-audit').textContent='Run scale audit';}
}
document.querySelectorAll('.gridnums').forEach(el=>el.innerHTML=Array.from({length:8},(_,i)=>'<span>'+(i+1)+'</span>').join(''));
$('cells').addEventListener('click',e=>{
 const btn=e.target.closest('[data-cell]');if(!btn)return;
 const i=+btn.dataset.cell, x=i%8, y=Math.floor(i/8);focusIndex=i;
 edit(()=>{const rows=active().rows,row=rows[y];rows[y]=row.slice(0,x)+(row[x]==='1'?'0':'1')+row.slice(x+1);});
 $('cells').children[i].focus({preventScroll:true});
});
$('cells').addEventListener('keydown',e=>{
 const btn=e.target.closest('[data-cell]');if(!btn)return;
 const i=+btn.dataset.cell,x=i%8,y=Math.floor(i/8);
 const targets={ArrowRight:8*y+Math.min(7,x+1),ArrowLeft:8*y+Math.max(0,x-1),ArrowDown:x+8*Math.min(7,y+1),ArrowUp:x+8*Math.max(0,y-1),Home:8*y,End:8*y+7};
 if(!(e.key in targets))return;e.preventDefault();focusIndex=targets[e.key];btn.tabIndex=-1;const next=$('cells').children[focusIndex];next.tabIndex=0;next.focus();
});
$('sheet').addEventListener('click',e=>{const tile=e.target.closest('[data-tile]');if(tile)view(()=>paper.selected=tile.dataset.tile);});
$('sheet').addEventListener('keydown',e=>{
 const tile=e.target.closest('[data-tile]');if(tile&&['Enter',' '].includes(e.key)){e.preventDefault();tile.dispatchEvent(new MouseEvent('click',{bubbles:true}));$('sheet').querySelector('[aria-pressed="true"]').focus();}
});
$('specimen').onchange=e=>view(()=>paper.selected=e.target.value);
$('undo').onclick=()=>history(undo,redo);$('redo').onclick=()=>history(redo,undo);
$('turn').onclick=()=>edit(()=>active().rows=Notch.transform(active().rows,1,0,0));
$('invert').onclick=()=>edit(()=>active().rows=active().rows.map(row=>[...row].map(v=>v==='1'?'0':'1').join('')));
$('more').onclick=()=>{$('morebox').hidden=!$('morebox').hidden;$('more').setAttribute('aria-expanded',String(!$('morebox').hidden));};
let modalAction;
function promptFor(title,label,value,max,action,message=''){
 $('dialogtitle').textContent=title;$('dialoglabel').textContent=label;$('dialogmessage').textContent=message;
 const field=$('dialoginput');field.hidden=max===0;field.required=!!max;field.maxLength=max;field.value=value;
 field.setCustomValidity('');$('confirm').textContent=max?'Apply':'Remove';modalAction=action;$('dialog').showModal();
 if(max){field.focus();field.select();}else $('cancel').focus();
}
$('dialoginput').oninput=()=>$('dialoginput').setCustomValidity('');
$('dialogform').onsubmit=e=>{
 e.preventDefault();const field=$('dialoginput'),v=field.value.trim();
 if(!field.hidden&&(!v||/[\x00-\x1f\x7f]/.test(v))){field.setCustomValidity('Enter a printable name.');field.reportValidity();return;}
 $('dialog').close();modalAction(v);
};
$('cancel').onclick=()=>$('dialog').close();
$('rename').onclick=()=>promptFor('Rename specimen','Specimen name',active().name,28,v=>edit(()=>active().name=v));
$('rename-plate').onclick=()=>promptFor('Rename plate','Plate title',paper.title,48,v=>edit(()=>paper.title=v));
function add(copy){
 if(paper.tiles.length>=Cabinet.LIMIT)return;
 edit(()=>{
  let n=1;while(paper.tiles.some(t=>t.id==='tile-'+n))n++;
  const t=active(), id='tile-'+n, name=copy?t.name.slice(0,23)+' copy':'Untitled '+n;
  paper.tiles.splice(selectedIndex()+1,0,{id,name,rows:copy?[...t.rows]:Array(8).fill('00000000')});paper.selected=id;
 });
}
$('add').onclick=()=>add(false);$('duplicate').onclick=()=>add(true);
function move(step){const i=selectedIndex(),j=i+step;if(j<0||j>=paper.tiles.length)return;edit(()=>[paper.tiles[i],paper.tiles[j]]=[paper.tiles[j],paper.tiles[i]]);}
$('earlier').onclick=()=>move(-1);$('later').onclick=()=>move(1);
$('remove').onclick=()=>{
 if(paper.tiles.length<=2)return;
 promptFor('Remove specimen?','','',0,()=>edit(()=>{
  const i=selectedIndex();paper.tiles.splice(i,1);paper.selected=paper.tiles[Math.min(i,paper.tiles.length-1)].id;paper.pair=null;
 }),'Remove “'+active().name+'” from this plate? Undo can restore it.');
};
$('scale').onchange=e=>view(()=>paper.scale=+e.target.value);
for(const setting of ['rotate','shift'])$(setting).onchange=e=>view(()=>paper[setting]=e.target.checked);
$('matrix').onclick=e=>{
 const button=e.target.closest('[data-pair]');if(button){
  const [i,j]=button.dataset.pair.split(',').map(Number);view(()=>paper.pair=[paper.tiles[i].id,paper.tiles[j].id]);
  $('matrix').querySelector('[data-pair="'+i+','+j+'"]').focus({preventScroll:true});
 }
};
$('closest').onclick=()=>view(()=>paper.pair=null);
function download(data,name,mime){
 const url=URL.createObjectURL(new Blob([data],{type:mime})), link=document.createElement('a');
 link.href=url;link.download=name;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
function filestem(){return paper.title.trim().replace(/[^\p{L}\p{N}_-]+/gu,'-').replace(/^-+|-+$/g,'')||'notch-plate';}
$('save').onclick=()=>{download(JSON.stringify(paper,null,2)+'\n',filestem()+'.notch.json','application/json');status('Project file downloaded.');};
$('export').onclick=()=>{download(Plate.plate(paper),filestem()+'.svg','image/svg+xml');status('A4 vector plate exported.');};
function renderAudit(){
 audit=ScaleReport.build(paper);
 const ids=new Map(paper.tiles.map((tile,i)=>[tile.id,Plate.code(i)]));
 $('audit-rows').innerHTML=audit.summary.map((row,i)=>{
   const idLabel=row.example.map(id=>ids.get(id)).join(' / ');
   const description=row.scaleOnlyCount?'Inspect scale loss':'Inspect closest';
   return '<div class="auditrow"><strong>'+row.size+' × '+row.size+'<small>'+(i?'Reduced':'Native')+'</small></strong><span>'+pct(row.minimumUnits/64)+'<small>Nearest distance</small></span><span>'+row.collisionCount+'<small>Identical pairs</small></span><span>'+row.scaleOnlyCount+'<small>Scale losses</small></span><button data-audit-row="'+i+'">'+description+'<small>'+idLabel+'</small></button></div>';
 }).join('');
 $('audit-tally').textContent='Scale losses are identical here and distinct at native size. '+pairCount(audit.pairs.length)+' × 4 sizes. '+(audit.rotate?'Quarter turns on':'Quarter turns off')+' · '+(audit.shift?'cyclic shifts on.':'cyclic shifts off.');
 $('audit-results').hidden=false;$('run-audit').textContent='Refresh audit';
}
$('run-audit').onclick=renderAudit;
$('audit-rows').onclick=e=>{
 const target=e.target.closest('[data-audit-row]');if(!target||!audit)return;
 const item=audit.summary[Number(target.dataset.auditRow)];
 view(()=>{paper.scale=item.size;paper.pair=item.example.slice();});
 const witness=$('witness');witness.setAttribute('tabindex','-1');witness.focus({preventScroll:true});
 witness.scrollIntoView({block:'center'});
};
$('save-audit').onclick=()=>{
 if(!audit)return;
 download(JSON.stringify(audit,null,2)+'\n',filestem()+'.scale-audit.json','application/json');status('All pair distances and alignment witnesses exported.');
};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';if(!file)return;
 try{
   if(file.size>128*1024)throw Error('Choose a project smaller than 128 KB.');
   const parsed=Cabinet.validate(JSON.parse(await file.text()));edit(()=>paper=parsed);status('Opened '+paper.title+'.');
 }catch(error){status('Open failed. '+(error instanceof SyntaxError?'The file is not valid JSON.':error.message));}
};
document.addEventListener('keydown',e=>{
 if($('dialog').open||['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName))return;
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();if(e.shiftKey)history(redo,undo);else history(undo,redo);}
});
refresh();if(initialNotice)status(initialNotice);
