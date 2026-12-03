"use strict";
const Diagram = (() => {
  const colors = {
    P1:["#622e22","#bd704c","#edba85"], P2:["#5a4821","#bb9953","#e4cf90"],
    P1s1:["#433c29","#998665","#ded1a6"], T1:["#543528","#b67f60","#f2c69d"],
    main:["#4b3a25","#b2956b","#f0d7a4"]
  };
  const xx={P1:136,P1s1:249,P2:359,T1:480};
  const yy=id => id === "T1" ? [91,58,24] : [184,247,308];
  const n=x=>Number(x.toFixed(2));
  function point(p,t) {
    const u=1-t;
    return [0,1].map(i=>u*u*u*p[0][i]+3*u*u*t*p[1][i]+3*u*t*t*p[2][i]+t*t*t*p[3][i]);
  }
  function braid(p,r,palette) {
    const length=p.slice(1).reduce((s,v,i)=>s+Math.hypot(v[0]-p[i][0],v[1]-p[i][1]),0);
    const steps=Math.ceil(length/1.5), strands=[[],[],[]];
    for(let i=0;i<=steps;i++){
      const t=i/steps, [x,y]=point(p,t), a=point(p,Math.max(0,t-.002)),b=point(p,Math.min(1,t+.002));
      const dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy)||1;
      strands.forEach((path,j)=>{
        const off=r*.55*Math.sin(t*length/(r*1.3)+j*2*Math.PI/3);
        path.push((i?"L":"M")+n(x-dy/len*off)+" "+n(y+dx/len*off));
      });
    }
    const path="M"+p[0].join(" ")+" C"+p.slice(1).map(v=>v.join(" ")).join(" ");
    return '<g fill="none" stroke-linecap="round"><path d="'+path+'" stroke="'+palette[0]+'" stroke-width="'+(2*r+1)+'"/><path d="'+path+'" stroke="'+palette[1]+'" stroke-width="'+(2*r-.6)+'"/>'+strands.map((d,j)=>'<path d="'+d.join(" ")+'" stroke="'+[palette[0],palette[2],palette[1]][j]+'" stroke-width="'+(r*.51)+'"/>').join("")+'</g>';
  }
  const path=(d,stroke,width)=>'<path d="'+d+'" stroke="'+stroke+'" stroke-width="'+width+'" fill="none" stroke-linejoin="round" stroke-linecap="round"/>';
  function knot(k,x,y,p,top) {
    let body="";
    if(k.kind==="single"){
      const spacing=Math.min(8,(top?24:39)/k.count);
      for(let i=0;i<k.count;i++){
        const v=(i-(k.count-1)/2)*spacing;
        body+=path("M-2 "+(v-3)+" C-10 "+(v-5)+" -6 "+(v+5)+" 3 "+(v+2)+" S6 "+(v-5)+" 0 "+v,p[0],3.6)+path("M-5 "+(v-1)+" Q0 "+(v+3)+" 5 "+(v-2),p[2],2.4);
      }
    }else if(k.kind==="long"){
      const space=top?2.3:3.5, height=k.count*space;
      body+=path("M-3 "+(-height/2)+" Q-9 0 -3 "+(height/2)+" M3 "+(-height/2)+" Q9 0 3 "+(height/2),p[0],3);
      for(let i=0;i<k.count;i++){
        const v=(i-k.count/2)*space;
        body+=path("M-5 "+(v+2)+" Q0 "+(v-1)+" 5 "+v,p[2],2.5);
      }
    }else if(k.kind==="eight"){
      const d="M0 -12 C-13 -14 -10 -3 0 1 C12 7 9 16 1 13 C-10 11 -8 4 0 0 C11 -8 8 -15 0 -12";
      body+=path(d,p[0],5)+path(d,p[2],2);
    }else if(k.kind==="lost" || k.kind==="covered"){
      body+='<rect x="-15" y="-14" width="30" height="28" rx="5" fill="#293e35" stroke="#d5bf91" stroke-dasharray="3 3"/>';
      if(k.kind==="lost") body+=path("M-3 -14 2 -8 -2 -4 M2 14 -1 9 2 6",p[2],2.6);
      else for(let i=-7;i<=7;i+=5) body+=path("M"+(i-4)+" 6 l8 -12","#d5bf91",1.8);
    }else if(k.kind==="unsupplied"){
      body+='<rect x="-13" y="-11" width="26" height="22" rx="3" fill="#31483d" stroke="#c3c2aa" stroke-dasharray="2 3"/><text y="4" text-anchor="middle" fill="#e3dfc8" font-size="13">—</text>';
    }else if(k.kind==="other" || k.kind==="pending"){
      body+='<circle r="12" fill="#58483b" stroke="#ead8a9"/><text text-anchor="middle" y="6" font-size="17" fill="#fff1d6">?</text>';
    }
    return '<g transform="translate('+x+' '+y+')">'+body+'</g>';
  }
  function draw(record, active=null, label="绳组观测图"){
    const out=[];
    out.push('<svg viewBox="0 0 560 375" role="group" aria-label="'+label+'" xmlns="http://www.w3.org/2000/svg"><defs><pattern id="weave" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 1H7 M1 0V7" stroke="#bcbca2" opacity=".07" stroke-width=".7"/></pattern></defs><rect width="560" height="375" fill="#263c34"/><rect width="560" height="375" fill="url(#weave)"/>');
    [184,247,308].forEach((y,i)=>{
      out.push('<path d="M57 '+y+' H536" stroke="#8f9e87" stroke-dasharray="3 6" opacity=".48"/><text x="15" y="'+(y+5)+'" fill="#d4d7bd" font-size="14">'+Khipu.positions[i]+'</text>');
    });
    const c=colors;
    out.push(braid([[13,113],[175,106],[358,144],[546,115]],4.4,c.main));
    out.push('<text x="14" y="95" fill="#d5d4bc" font-size="14">主绳</text>');
    for(const id of ["P1","P2","T1"]){
      const x=xx[id], y={P1:116,P2:125,T1:122}[id],end=id==="T1"?8:333;
      out.push(braid([[x,y],[x-2,(y+end)/2],[x+1,(y+end)/2],[x,end]],2.7,c[id]));
      out.push(path("M"+(x-6)+" "+(y-2)+"q3 -8 8 0t-4 6",c[id][0],4),path("M"+(x-6)+" "+(y-2)+"q3 -8 8 0t-4 6",c[id][2],2.3));
    }
    out.push(braid([[136,143],[162,146],[242,144],[249,173]],2.2,c.P1s1),
      braid([[249,173],[248,221],[251,290],[249,333]],2.2,c.P1s1));
    out.push('<text x="445" y="151" fill="#f1d3af" font-size="14">T1 顶部绳</text>');
    yy("T1").forEach((y,i)=>out.push('<text x="502" y="'+(y+4)+'" fill="#d4d7bd" font-size="12">'+Khipu.positions[i]+'</text>'));
    for(const id of ["P1","P1s1","P2","T1"]){
      const x=xx[id], ys=yy(id), selected=active?.id===id;
      for(let i=0;i<3;i++){
        const y=ys[i];
        if(selected && active.i===i) out.push('<rect x="'+(x-25)+'" y="'+(y-(id==="T1"?15:23))+'" width="50" height="'+(id==="T1"?30:46)+'" fill="#d8ae65" fill-opacity=".12" rx="7" stroke="#f7d490" stroke-width="2"/>');
        out.push(knot(record.cords[id][i],x,y,c[id],id==="T1"));
        if(active) out.push('<rect role="button" tabindex="0" data-zone="'+id+','+i+'" aria-label="选择 '+id+' '+Khipu.positions[i]+'" x="'+(x-24)+'" y="'+(y-(id==="T1"?15:24))+'" width="48" height="'+(id==="T1"?30:48)+'" fill="transparent" style="cursor:pointer"/>');
      }
      if(id!=="T1") out.push('<text x="'+x+'" y="359" text-anchor="middle" fill="'+(selected?"#ffe4a3":"#daddc7")+'" font-size="15" font-weight="'+(selected?700:500)+'">'+id+' '+(id==="P1s1"?"支绳":"悬绳")+'</text>');
    }
    out.push('</svg>'); return out.join("");
  }
  function key(){
    const examples=[[{kind:"single",count:3},"三枚单结","百位读 300，十位读 30"],
      [{kind:"eight"},"八字结","个位读 1"],[{kind:"long",count:5},"五圈长结","个位读 5"]];
    return examples.map(([mark,name,reading])=>'<div><svg aria-hidden="true" viewBox="0 0 52 58"><rect width="52" height="58" rx="4" fill="#263c34"/>'+
      braid([[26,4],[26,18],[26,40],[26,54]],2,colors.P1)+knot(mark,26,29,colors.P1,false)+'</svg><span><b>'+name+'</b><small>'+reading+'</small></span></div>').join("");
  }
  return {draw,key};
})();
