/* Strata Press. Coordinates are section-space heights, positive upwards. */
'use strict';
const Strata = (() => {
  const materials = {
    shale: {name:'Blue shale', fill:'#344953', ink:'#b5c2ac', grain:'dash'},
    clay: {name:'Rose clay', fill:'#cc8275', ink:'#80463c', grain:'dash'},
    sand: {name:'Ochre sand', fill:'#dfa748', ink:'#8e5f36', grain:'dot'},
    lime: {name:'Pale limestone', fill:'#ddd7af', ink:'#8d896d', grain:'block'},
    iron: {name:'Ironstone', fill:'#a74932', ink:'#e5a06f', grain:'grain'},
    ash: {name:'Volcanic ash', fill:'#8a9d96', ink:'#4c635d', grain:'dot'},
  };
  const WIDTH=900, COLS=181, DX=WIDTH/(COLS-1), MAX_EVENTS=24;
  const field=(fn)=>Array.from({length:COLS},(_,i)=>fn(i*DX/WIDTH));
  const wave=(x)=>Math.sin(2*Math.PI*x);
  const fmt=n=>(Math.round(n*10)/10).toString();
  const defaults=()=>({format:'strata-press/2',seed:417,events:[
    {id:1,type:'deposit',amount:69,material:'shale'},
    {id:2,type:'deposit',amount:56,material:'sand'},
    {id:3,type:'deposit',amount:50,material:'iron'},
    {id:4,type:'fault',amount:76,position:62},
    {id:5,type:'deposit',amount:44,material:'lime'},
    {id:6,type:'erosion',amount:69,position:28},
    {id:7,type:'deposit',amount:43,material:'clay'},
  ]});
  const integer=(x,min,max)=>Number.isInteger(x)&&x>=min&&x<=max;
  function validate(raw) {
    if(!raw || !['strata-press/1','strata-press/2'].includes(raw.format)||!integer(raw.seed,0,999999)||!Array.isArray(raw.events)||raw.events.length>MAX_EVENTS)
      throw Error('Expected a Strata Press recipe with a seed from 0 to 999999 and up to 24 events.');
    const ids=new Set();
    const events=raw.events.map((e,index)=>{
      if(!e||!integer(e.id,1,1000000)||ids.has(e.id)||!['deposit','erosion','fault'].includes(e.type))
        throw Error('Invalid event or duplicate ID at row '+(index+1)+'.');
      ids.add(e.id);
      if(!integer(e.amount,e.type==='fault'?-100:1,100)||e.amount===0) throw Error('Invalid amount at row '+(index+1)+'.');
      const event={id:e.id,type:e.type,amount:e.amount};
      if(e.type==='deposit'){
        if(typeof e.material!=='string'||!Object.hasOwn(materials,e.material)) throw Error('Unknown material at row '+(index+1)+'.');
        event.material=e.material;
      } else {
        if(!integer(e.position,5,95)) throw Error('Position must be between 5 and 95 at row '+(index+1)+'.');
        event.position=e.position;
      }
      return event;
    });
    return {format:raw.format,seed:raw.seed,events};
  }
  function noise(seed,id) {
    let state=(Math.imul(seed+1,0x9e3779b1)^Math.imul(id+7,0x85ebca77))>>>0;
    return ()=>{state=(Math.imul(state,1664525)+1013904223)>>>0; return state/4294967296;};
  }
  function model(recipe,step=recipe.events.length) {
    const rand=noise(recipe.seed,0), a=rand(), b=rand(), c=rand();
    let surface=field(x=>80+29*wave(x*.8+a)+23*wave(x*1.65+b)+12*wave(x*3.2+c)+3*wave(x*9+a));
    const beds=[{id:0,material:'base',bottom:field(()=>-3000),birth:surface.slice(),top:surface.slice()}];
    for(const event of recipe.events.slice(0,step)) {
      const r=noise(recipe.seed,event.id), p=r(), q=r(), f=r();
      if(event.type==='deposit') {
        const top=field(x=>{
          const i=Math.round(x*(COLS-1));
          // Preserve the original four-point sampler when rebuilding an archived edition.
          const legacy=recipe.format==='strata-press/1';
          let localMean;
          if(legacy) {
            localMean=(surface[Math.max(0,i-12)]+surface[Math.max(0,i-6)]+surface[Math.min(COLS-1,i+6)]+surface[Math.min(COLS-1,i+12)])/4;
          } else {
            let sum=0;
            for(let j=-12;j<=12;j++) {
              const column=Math.max(0,Math.min(COLS-1,i+j));
              sum+=(13-Math.abs(j))*surface[column];
            }
            localMean=sum/169;
          }
          const thickness=event.amount*(1+.42*wave(x*(1.05+f*.55)+p)+.15*wave(x*3.1+q)+.035*wave(x*9+p));
          return surface[i]+Math.max(1,thickness+(legacy ? 0.76 : 0.94)*(localMean-surface[i]));
        });
        beds.push({id:event.id,material:event.material,bottom:surface.slice(),birth:top.slice(),top:top.slice()});
        surface=top;
      } else if(event.type==='fault') {
        // A sharp, finite offset. Older contacts move as one crustal block.
        const shift=field(x=>x>=event.position/100?-event.amount:0);
        for(const bed of beds) for(const key of ['bottom','birth','top']) bed[key]=bed[key].map((y,i)=>y+shift[i]);
        surface=surface.map((y,i)=>y+shift[i]);
      } else {
        // Cut through already exposed beds; their original bedding survives below the cut.
        const cut=surface.map((y,i)=>{
          const x=i/(COLS-1), t=(x-event.position/100)/(.09+.16*f);
          return y-event.amount*Math.exp(-t*t)*(1+.12*wave(x*4+q));
        });
        for(const bed of beds) bed.top=bed.top.map((y,i)=>Math.max(bed.bottom[i],Math.min(y,cut[i])));
        surface=cut;
      }
    }
    return {beds,surface};
  }
  function pattern(material,idx){
    const {fill,ink,grain}=material;
    const mark={
      dot:'<circle cx="3" cy="3" r=".9"/><circle cx="13" cy="7" r=".65"/><circle cx="20" cy="2" r=".6"/>',
      block:'<path d="M0 4h10m2 0h8m-10 0v3m7 4v-2" fill="none" stroke="currentColor" stroke-width=".75"/>',
      dash:'<path d="m2 5 8-1m5 5 5-.5" stroke="currentColor" stroke-width=".8"/>',
      grain:'<path d="m4 2 1 2-2 .5z m9 7 3 1-1-3z m6-5 1 1-1 1z"/>',
    }[grain];
    return '<pattern id="grain'+idx+'" width="23" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(-4)"><rect width="23" height="12" fill="'+fill+'"/><g color="'+ink+'" fill="'+ink+'" opacity=".52">'+mark+'</g></pattern>';
  }
  function print(recipe,step=recipe.events.length) {
    const {beds,surface}=model(recipe,step);
    const high=Math.max(...surface), low=Math.min(0,...surface)-22;
    const scale=Math.min(1.14,310/Math.max(1,high-low));
    const y=h=>391-(h-low)*scale;
    const points=(arr,reverse=false)=>arr.map((_,j)=>{
      const i=reverse?arr.length-1-j:j;
      return fmt(i*DX)+','+fmt(y(arr[i]));
    }).join(' ');
    const section=(upper,lower)=>'M'+points(upper)+' L'+points(lower,true)+' Z';
    const base={name:'Basement',fill:'#322d37',ink:'#ac8272',grain:'grain'};
    const palette=[base,...Object.values(materials)];
    const defs=palette.map(pattern).join('')+'<clipPath id="sp-print-frame"><rect width="900" height="391"/></clipPath>';
    let graphic='<rect width="900" height="391" fill="#ecddbd"/>';
    const random=noise(recipe.seed,7001), sunX=660+Math.round(random()*105);
    graphic+='<circle cx="'+sunX+'" cy="72" r="28" fill="#bd5a3a"/>';
    // Distant relief shares the seed, but stays behind the geological section.
    for(let band=0;band<2;band++){
      const p=random(),q=random();
      const ridge=field(x=>55+band*21+17*wave(x*1.1+p)+8*wave(x*3.4+q));
      graphic+='<path d="M'+ridge.map((v,i)=>fmt(i*DX)+','+fmt(161-v*.5+band*31)).join(' ')+' V391H0Z" fill="'+['#d6b796','#c69c7e'][band]+'"/>';
    }
    let cuts='';
    beds.forEach((bed,i)=>{
      const mat=bed.id===0?base:materials[bed.material], path=section(bed.top,bed.bottom);
      const pid=palette.indexOf(mat);
      cuts+='<clipPath id="bed'+i+'"><path d="'+path+'"/></clipPath>';
      graphic+='<path d="'+path+'" fill="url(#grain'+pid+')"/>';
      const r=noise(recipe.seed,bed.id+800), phase=r();
      let lines='';
      if(bed.id===0){
        for(let j=0;j<9;j++){
          const arr=bed.birth.map((v,k)=>v-(6+j*10)*(1+.2*wave(k/120+phase)));
          lines+='M'+points(arr)+' ';
        }
      }else{
        const count=bed.material==='lime'?5:9;
        for(let j=1;j<count;j++){
          const s=j/count;
          const arr=bed.birth.map((top,k)=>{
            const x=k/(COLS-1);
            const bending=Math.sin(Math.PI*s)*(.055*wave(x*2.6+phase+j*.03)+.025*wave(x*7.5+phase));
            return bed.bottom[k]+(top-bed.bottom[k])*(s+bending);
          });
          lines+='M'+points(arr)+' ';
        }
      }
      graphic+='<path clip-path="url(#bed'+i+')" d="'+lines+'" fill="none" stroke="'+mat.ink+'" stroke-opacity=".84" stroke-width=".97"/>';
      graphic+='<path clip-path="url(#bed'+i+')" d="M'+points(bed.top)+'" fill="none" stroke="#443a38" stroke-width="1.2"/>';
    });
    graphic+='<path d="M'+points(surface)+'" fill="none" stroke="#473a36" stroke-width="1.7"/>';
    // Typography is part of the self-contained print, including its frame and caption.
    const plate=String(recipe.seed).padStart(4,'0');
    return '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="502" viewBox="0 0 960 502" role="img" aria-label="Geological cross-section, seed '+plate+', after '+step+' events"><defs>'+defs+cuts+'</defs><rect width="960" height="502" fill="#f6ebd3"/><g fill="#483e36" font-family="monospace" font-size="11" letter-spacing="2"><text x="30" y="29">STRATA PRESS</text><text x="930" y="29" text-anchor="end">FIELD PLATE '+plate+'</text></g><svg x="30" y="44" width="900" height="391" viewBox="0 0 900 391"><g clip-path="url(#sp-print-frame)">'+graphic+'</g></svg><g fill="#3b332f"><text x="30" y="473" font-family="Georgia,serif" font-size="23" font-style="italic">Basin section</text><text x="930" y="469" text-anchor="end" font-family="monospace" font-size="11" letter-spacing="1.5">A — A′  /  EVENT '+String(step).padStart(2,'0')+'</text></g></svg>';
  }
  return {materials,defaults,validate,model,print,MAX_EVENTS};
})();
if(typeof module!=='undefined') module.exports=Strata;
