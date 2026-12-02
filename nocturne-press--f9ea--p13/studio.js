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
      if(file.size>3000000)throw Error('Choose a Nocturne SVG or a JSON recipe under 3 MB.');
      const input=(await file.text()).trim();
      let encoded=input;
      if(input.startsWith('<')){
        const doc=new DOMParser().parseFromString(input,'image/svg+xml');
        const root=doc.documentElement;
        const meta=Array.from(root.children).find(el=>el.localName==='metadata' && el.namespaceURI===root.namespaceURI && el.id==='recipe');
        if(root.localName!=='svg'||root.namespaceURI!=='http://www.w3.org/2000/svg'||!meta)throw Error('This SVG has no Nocturne recipe.');
        encoded=meta.textContent;
      }
      if(encoded.length>16384)throw Error('Recipe exceeds 16 KB.');
      let raw;
      try{raw=JSON.parse(encoded);}catch{throw Error('Choose a valid JSON recipe or Nocturne SVG.');}
      replace(Press.recipe(raw));tell('Recipe opened.');
    }catch(e){tell(e.message,true);}
    $('file').value='';
  };
  $('notes').onclick=()=>$('help').showModal();
  document.querySelectorAll('.dismiss').forEach(b=>b.onclick=()=>b.closest('dialog').close());
  $('inspect').onclick=()=>{
    $('large').innerHTML=svg;$('large').style.width='100%';$('zoom').value='1';
    const select=$('find-figure');
    select.replaceChildren(new Option(g.groups.length?'Whole plate':'No figures',''));
    g.groups.forEach((group,i)=>select.add(new Option(Plate.roman[i]+' · '+group.name,String(i))));
    select.disabled=!g.groups.length;$('location').textContent='';
    $('inspection').showModal();$('loupe').scrollTo(0,0);
  };
  function zoomAt(scale,point){
    $('zoom').value=String(scale);$('large').style.width=(scale*100)+'%';
    const pane=$('loupe'), plate=$('large');
    pane.scrollTo(point.x*plate.clientWidth-pane.clientWidth/2,point.y*plate.clientHeight-pane.clientHeight/2);
  }
  $('zoom').onchange=()=>{
    const pane=$('loupe'), plate=$('large');
    const point={x:(pane.scrollLeft+pane.clientWidth/2)/plate.clientWidth,
      y:Math.min(1,(pane.scrollTop+pane.clientHeight/2)/plate.clientHeight)};
    zoomAt(Number($('zoom').value),point);
  };
  $('find-figure').onchange=()=>{
    const value=$('find-figure').value;
    if(value===''){zoomAt(1,{x:.5,y:.5});$('location').textContent='';return;}
    const group=g.groups[Number(value)],head=g.stars[group.ids[0]];
    const col=Math.floor(8*(head.x-Press.R.x)/Press.R.w);
    const row=Math.floor(4*(head.y-Press.R.y)/Press.R.h)+1;
    const points=group.ids.map(id=>g.stars[id]);
    const xs=points.map(p=>p.x),ys=points.map(p=>p.y);
    const x=(Math.max(...xs)+Math.min(...xs))/2;
    const y=(Math.max(...ys)+Math.min(...ys))/2;
    $('location').textContent=group.name+' · head in '+Plate.cells[col]+row+' · '+points.length+' linked stars';
    zoomAt($('loupe').clientWidth<600?4:2,{x:x/1200,y:y/800});
  };
})();
