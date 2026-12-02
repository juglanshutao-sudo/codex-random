(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  let state=Press.DEFAULT, g,svg,invalid=false;
  try{const old=localStorage.getItem('nocturne-press:1');if(old)state=Press.recipe(JSON.parse(old));}catch{}
  function tell(message,error=false){$('status').textContent=message;$('status').dataset.error=String(error);}
  function validSeed(valid){
    invalid=!valid;$('seed').setAttribute('aria-invalid',String(!valid));
    ['save','export'].forEach(k=>$(k).disabled=!valid);
  }
  function show(next){
    state=Press.recipe(next);g=Press.geometry(state);svg=Plate.render(g);
    $('art').innerHTML=svg;$('plate-name').textContent=g.title;
    $('density').value=state.density;$('figures').value=state.figures;
    $('density-out').value=String(g.stars.length)+' stars';$('figures-out').value=String(state.figures);
    document.querySelectorAll('[data-field]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.field===state.field)));
    document.querySelectorAll('[data-ink]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.ink===state.ink)));
    try{localStorage.setItem('nocturne-press:1',JSON.stringify(state));}catch{}
  }
  function replace(next){$('seed').value=next.seed;validSeed(true);show(next);}
  function update(key,value){show({...state,[key]:value});if(!invalid)tell('');}
  replace(state);
  $('seed').oninput=()=>{
    try{const next=Press.recipe({...state,seed:$('seed').value});validSeed(true);update('seed',next.seed);}
    catch(e){validSeed(false);tell(e.message,true);}
  };
  $('shuffle').onclick=()=>{
    const nums=crypto.getRandomValues(new Uint32Array(2));
    const names=['Thistle','Finch','Lantern','Dusk','Willow','Cairn','Mallow','Aster'];
    replace({...state,seed:names[nums[0]%names.length]+' '+(nums[1]%1000000).toString(36).toUpperCase()});tell('New seed set.');
  };
  document.querySelectorAll('[data-field]').forEach(b=>b.onclick=()=>update('field',b.dataset.field));
  document.querySelectorAll('[data-ink]').forEach(b=>b.onclick=()=>update('ink',b.dataset.ink));
  ['density','figures'].forEach(k=>$(k).oninput=()=>update(k,Number($(k).value)));
  function download(type,data,ext){
    const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');
    a.href=url;a.download=g.title.toLowerCase().replace(/ /g,'-')+'.'+ext;
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),3000);
  }
  $('export').onclick=()=>{download('image/svg+xml',svg,'svg');tell('Print exported as SVG.');};
  $('save').onclick=()=>{download('application/json',JSON.stringify(state,null,2)+'\n','json');tell('Recipe saved.');};
  $('load').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    const file=$('file').files[0];if(!file)return;
    try {
      if(file.size>16384)throw Error('Recipe exceeds 16 KB.');
      let raw;
      try{raw=JSON.parse(await file.text());}catch{throw Error('Choose a valid JSON recipe.');}
      replace(Press.recipe(raw));tell('Recipe opened.');
    }catch(e){tell(e.message,true);}
    $('file').value='';
  };
  $('notes').onclick=()=>$('help').showModal();
  document.querySelectorAll('.dismiss').forEach(b=>b.onclick=()=>b.closest('dialog').close());
  $('inspect').onclick=()=>{
    $('large').innerHTML=svg;$('large').style.width='100%';$('zoom').value='1';
    $('inspection').showModal();$('loupe').scrollTo(0,0);
  };
  $('zoom').onchange=()=>$('large').style.width=Number($('zoom').value)*100+'%';
})();
