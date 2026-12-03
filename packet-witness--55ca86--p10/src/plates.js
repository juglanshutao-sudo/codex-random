(function(root){
  "use strict";
  const {walk,tag}=root.PacketWitness;
  const colors={L:"#ebd6a1",M:"#e6e3cf",R:"#c3d5c7",N:"#ead9ad",S:"#e6e3cf",W:"#c1d2c9",E:"#e6c1aa"};
  const point=p=>p.join(",");
  function paper(c,stack,holes=[],showAxes=true){
    const w=c.width,h=c.height;
    const body=stack.map(f=>{
      const cx=f.poly.reduce((s,p)=>s+p[0],0)/f.poly.length,cy=f.poly.reduce((s,p)=>s+p[1],0)/f.poly.length;
      return '<polygon fill="'+colors[f.id]+'" stroke="#435849" stroke-width=".45" points="'+f.poly.map(point).join(" ")+'"/><text x="'+cx+'" y="'+(cy+2)+'" text-anchor="middle" fill="#3a5144" font-size="6">'+tag(f)+'</text>';
    }).join("");
    const axes=!showAxes?"":w===150?
      '<path d="M50 0v60 M100 0v60" />':'<path d="M0 0l80 80 M80 0L0 80"/>';
    let ticks="";
    for(let x=0;x<=w;x+=5){ticks+='<path d="M'+x+' -2v-'+(x%10===0?2:1)+'"/>';if(x%20===0)ticks+='<text stroke="none" x="'+x+'" y="-5">'+x+'</text>';}
    for(let y=0;y<=h;y+=5){ticks+='<path d="M-2 '+y+'h-'+(y%10===0?2:1)+'"/>';if(y%20===0)ticks+='<text stroke="none" text-anchor="end" x="-5" y="'+(y+1)+'">'+y+'</text>';}
    const marks=holes.map(([x,y])=>'<g transform="translate('+x+' '+y+')"><circle r="2.8" fill="#fff9e7" stroke="#a93f24" stroke-width=".7"/><circle r=".8" fill="#a93f24"/><path d="M-4.6 0h1.8m5.6 0h1.8M0 -4.6v1.8m0 5.6v1.8" stroke="#a93f24" stroke-width=".5"/></g>').join("");
    return '<svg class="plate" role="img" aria-label="纸面方位与孔位，毫米坐标" viewBox="-12 -13 '+(w+20)+' '+(h+20)+'" xmlns="http://www.w3.org/2000/svg" font-family="monospace"><g fill="#56665a" stroke="#718070" stroke-width=".3" text-anchor="middle" font-size="2.8">'+ticks+'</g>'+body+'<g stroke="#344e47" stroke-width=".7" stroke-dasharray="1.3 1.3">'+axes+'</g>'+marks+'</svg>';
  }
  function specimen(c,holes){return paper(c,walk(c,c.histories[0])[0],holes);}
  root.Plates={paper,specimen};
})(globalThis);
