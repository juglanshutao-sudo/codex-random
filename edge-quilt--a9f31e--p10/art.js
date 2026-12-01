"use strict";
const QuiltArt = (() => {
  // XML 1.0 Char production, including valid supplementary Unicode scalars.
  const forbiddenXml=/[^\u0009\u000A\u000D\u0020-\uD7FF\uE000-\uFFFD\u{10000}-\u{10FFFF}]/gu;
  const esc=s=>String(s).replace(forbiddenXml,"�").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"})[c]);
  const f=n=>Math.round(n*10)/10;
  function rng(key){
    let h=37;
    for(const c of String(key))h=Math.imul(h,31)+c.charCodeAt(0)|0;
    return ()=>{h=(Math.imul(h,1664525)+1013904223)>>>0;return h/4294967296;};
  }
  function defs(p){
    return '<defs><clipPath id="'+p+'-clip"><rect width="100" height="100"/></clipPath>'+
      '<pattern id="'+p+'-grain" patternUnits="userSpaceOnUse" width="17" height="19"><path d="M2 3l1.3-.3m5 7l.7-.2m6 5l1-.5" stroke="#806d48" opacity=".39" stroke-width=".75"/></pattern>'+
      '<g id="'+p+'-pine"><path d="M-5 1q2 2 8-.4" fill="none" stroke="#798866"/><path d="M0 0l.3-13" stroke="#354f42" stroke-width="1.2"/><path d="M.1-21l-3.1 7 1.5-.3-3.5 6.4 2.1-.6-4 6.4q6.4 2 12.4-.7L1.9-9l2 .5-3-5.6 1.3.4z" fill="#698268" stroke="#3e5b4a" stroke-width=".9"/><path d="M0-16l-.5 11m.5-6l-2.2 2.7m2.4 1.2L3-5.6" stroke="#b6bd8c" stroke-width=".8" fill="none"/></g>'+
      '<g id="'+p+'-alder"><path d="M-5 1l10-.7" stroke="#829070"/><path d="M0 .8l.8-9" stroke="#4c5944" stroke-width="1.4"/><path d="M-4-5.5q-5-1-3.1-6-1.8-2.7 1-5 0-4.2 3.8-4.8 3.2-2.5 5.6 1.1 4-.4 4.4 4.4 3.8 4-1.2 6.4 0 3.8-5 3.4z" fill="#94a17a" stroke="#50684f"/><path d="M-4-16q0-2 2-2m1.6 3q2-2 3.4 0m-6.6 5q1.5 1 3-.6m.6 1.6L0-5l3.4-5" stroke="#647c5f" fill="none" stroke-width="1"/></g>'+
      '<g id="'+p+'-reed" fill="none" stroke="#77835c" stroke-width="1.1" stroke-linecap="round"><path d="M-4 .4l-2.1-4M-1 0l.3-6m1.4 6.2l2.4-3.8m2.5 3.6L6-2.5"/><path d="M-6.7 1.3l6.3.2" stroke="#b1a77c"/></g>'+
      '<g id="'+p+'-house" stroke="#675c45" stroke-width="1" stroke-linejoin="round"><path d="M-7 0v-7l5-4 8 2v8z" fill="#e9d7ac"/><path d="M-9-7l6-7 9 2 3.5 7-11.5-2-3 2z" fill="#b67756"/><path d="M-2-7v6m5-5.3v3m-8-2.2v2.3" fill="none"/><path d="M1-11l2.5 4m.2-3.2l1.8 3" stroke="#e0a37c" fill="none"/></g>'+
      '<g id="'+p+'-field" stroke="#aa9f6d" stroke-width=".95" fill="none"><path d="M-11 3q12-4 20-12m-18 15Q3 1 12-6m-17 14Q5 5 13-2m-13 12l12-7m-24-3L5-10"/></g></defs>';
  }
  const ports=[[50,-1],[101,50],[50,101],[-1,50]];
  const inside=[[50,24],[76,50],[50,76],[24,50]];
  function paths(edges,code){
    const sides=edges.flatMap((e,i)=>e===code?[i]:[]),samples=[],traces=[];
    function curve(a,c1,c2,b){
      traces.push('M'+a+' C'+c1+' '+c2+' '+b);
      for(let k=0;k<=24;k++){const t=k/24,u=1-t;samples.push([0,1].map(i=>u*u*u*a[i]+3*u*u*t*c1[i]+3*u*t*t*c2[i]+t*t*t*b[i]));}
    }
    if(sides.length===2){
      const [a,b]=sides;curve(ports[a],inside[a],inside[b],ports[b]);
    }else if(sides.length){
      for(const i of sides)curve(ports[i],inside[i],[50,50],[50,50]);
    }
    return {path:traces.join(" "),samples};
  }
  function ink(d,c,w,extra=""){
    return d ? '<path d="'+d+'" fill="none" stroke="'+c+'" stroke-width="'+w+'" stroke-linejoin="round" stroke-linecap="round" '+extra+'/>' : "";
  }
  function tile(t,x,y,seed,p){
    const random=rng(seed+"|"+t.id+"|"+x+"|"+y);
    const water=paths(t.edges,1),track=paths(t.edges,2);
    function clear(a,b,waterGap,trackGap){
      return water.samples.every(([u,v])=>(a-u)**2+(b-v)**2>waterGap**2) &&
        track.samples.every(([u,v])=>(a-u)**2+(b-v)**2>trackGap**2);
    }
    const items=[];
    const add=(k,a,b,s)=>items.push({b,svg:'<use href="#'+p+'-'+k+'" transform="translate('+f(a)+' '+f(b)+') scale('+f(s)+')"/>'});
    let haze='';
    for(let i=0;i<6;i++){
      const a=random()*100,b=random()*100,w=10+random()*24;
      haze+='<path d="M'+f(a-w)+' '+f(b)+'q'+f(w)+' -5 '+f(w*1.75)+' -2t'+f(w*.4)+' 3q-'+f(w)+' 4 -'+f(2*w)+' 1z" fill="'+(i%2?"#c8caa3":"#d5c79d")+'" opacity=".42"/>';
    }
    const centerT=[random()*55+23,random()*45+32];
    for(let i=0;i<43;i++){
      const a=3+94*random(),b=5+92*random();
      if(clear(a,b,14,5))add("reed",a,b,.4+random()*.24);
    }
    for(let i=0;i<50;i++){
      const a=centerT[0]+(random()+random()-1)*70,b=centerT[1]+(random()+random()-1)*59;
      if(a<8||a>92||b<18||b>97||!clear(a,b-5,17,9))continue;
      if(t.motif==="grove" && i<32)add(i%4?"pine":"alder",a,b,.62+random()*.37);
      if(t.motif==="reed" && i<30)add("reed",a,b,1.05+random()*.3);
      if(t.motif==="field" && i<9 && clear(a,b,24,14))add("field",a,b,.8+random()*.35);
      if(t.motif==="croft" && i<10 && clear(a,b,23,11) && !items.some(q=>q.kind==="house" && Math.hypot(q.a-a,q.b-b)<17)){
        add("house",a,b,.8);Object.assign(items.at(-1),{a,kind:"house"});
      }
    }
    const ground='<rect width="100" height="100" fill="#e6ddbb"/>'+haze+'<rect width="100" height="100" fill="url(#'+p+'-grain)"/>';
    const rivers=ink(water.path,"#a8a579",27)+ink(water.path,"#e3d9af",25)+ink(water.path,"#617f70",21.8)+ink(water.path,"#9cc1b3",20)+ink(water.path,"#87b0a2",12)+ink(water.path,"#aacbbc",9)+ink(water.path,"#c7d9c3",.85,'stroke-dasharray="6 7 1 8"');
    const roads=ink(track.path,"#82745a",5.4)+ink(track.path,"#efe0b8",3.7)+ink(track.path,"#b78d66",1.15,'stroke-dasharray="3 3"');
    const bridge=water.path && track.path && water.samples.some(([a,b])=>track.samples.some(([u,v])=>(a-u)**2+(b-v)**2<9)) ?
      ink(track.path,"#74634a",6.4)+ink(track.path,"#e5caa1",4)+ink(track.path,"#966d4c",1,'stroke-dasharray="2 3"') : roads;
    return '<g transform="translate('+x*100+' '+y*100+')" clip-path="url(#'+p+'-clip)">'+ground+
      items.sort((a,b)=>a.b-b.b).map(o=>o.svg).join("")+rivers+bridge+'</g>';
  }
  function thumb(t,id){
    return '<svg aria-hidden="true" viewBox="0 0 100 100">'+defs(id)+tile(t,0,0,"card",id)+'</svg>';
  }
  function map(p,r,id="atlas"){
    const W=p.width*100,H=p.height*100;
    const library=new Map(p.tiles.map(t=>[t.id,t]));
    let s='<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'" height="'+H+'" viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc(p.title)+'"><title>'+esc(p.title)+'</title>'+defs(id)+'<rect width="100%" height="100%" fill="#e8e1c9"/>';
    for(let i=0;i<p.width*p.height;i++){
      const t=library.get(r.map?r.map[i]:p.pins[i]);
      if(t)s+=tile(t,i%p.width,Math.floor(i/p.width),p.seed,id);
    }
    return s+'</svg>';
  }
  return {map,thumb,esc};
})();
