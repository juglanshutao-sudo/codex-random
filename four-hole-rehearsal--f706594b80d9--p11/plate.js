/* Original cover illustration and orthographic projection of the physical thread. */
(function(root){
 const fmt=n=>Number(n.toFixed(2));
 const dPath=(pts)=>pts.map((p,i)=>(i?'L':'M')+fmt(p[0])+' '+fmt(p[1])).join(' ');
 function coverArt(front,spineRight){
   let lines='';
   for(let i=0;i<44;i++){
     let points=[];
     for(let x=-4;x<106;x+=1.1){
       const a=x/100;
       const ridge=78+17*Math.sin(a*5.6+.6)+9*Math.sin(a*12.8+.3)+3*Math.sin(a*26);
       const y=ridge+i*(1.36+.34*Math.sin(a*5.3+i*.046))+.035*i*i;
       points.push([x,y]);
     }
     lines+='<path d="'+dPath(points)+'"/>';
   }
   let clouds='';
   for(let i=0;i<19;i++){
     const y=36+i*1.75;
     const x=6+(i*13)%46;
     clouds+='<path d="M'+x+' '+y+'q9 -1.3 21 .2m3 .1 6 .1"/>';
   }
   const art=(front?'#294d4c':'#384e4b'),moon=spineRight?40:61,slip=spineRight?11:75;
   return '<rect width="100" height="140" fill="'+art+'"/><g clip-path="url(#art)">'
     +'<g opacity=".18" stroke="#b7c9ac" stroke-width=".27">'+clouds+'</g>'
     +'<circle cx="'+moon+'" cy="55" r="13.2" fill="'+(front?'#c8aa71':'#a1a68a')+'"/>'
     +'<path d="M0 93Q14 87 24 79t25-7 25-8 26-5v81H0z" fill="#365c54"/>'
     +'<path d="M0 86Q14 69 29 80t25 1 26-10 20 4v65H0z" fill="#2a4e4a"/>'
     +'<g fill="none" stroke="#b8c3a5" opacity=".65" stroke-width=".32">'+lines+'</g>'
     +'<rect width="100" height="140" fill="url(#cloth)"/>'
     +(front?'<rect x="'+slip+'" y="10" width="13.5" height="38" fill="#d5cdb3"/><rect x="'+(slip+1.3)+'" y="11.6" width="10.9" height="34.8" fill="none" stroke="#918b75" stroke-width=".25"/><g fill="#34453e" font-family="Noto Serif CJK SC,serif" text-anchor="middle" font-size="7.8">'+['山','川','集'].map((c,i)=>'<text x="'+(slip+6.75)+'" y="'+(22+i*9.5)+'">'+c+'</text>').join('')+'</g>':'')
     +'</g>';
 }
 function plate(p,b,done,face) {
   const front=face==='front',right=(p.side==='right')===front;
   const scale=Math.min(258/p.height,250/p.width),w=p.width*scale,h=p.height*scale;
   const x=(540-w)/2,y=(320-h)/2-2,si=right?1:-1;
   const hole=(i)=>{const pt=b.hole(i,face);return [x+pt.x*scale,y+pt.y*scale]};
   const project=pt=>[x+(front?pt.x:p.width-pt.x)*scale,y+pt.y*scale];
   const at=done===0?b.steps[0]:b.steps[Math.min(done-1,13)];
   const next=b.steps[done],active=next?next.hole:at.hole;
   const viewport=matchMedia('(max-width:640px)').matches?'78 0 384 320':'0 0 540 320';
   let v='<svg viewBox="'+viewport+'" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="'+(front?'正面':'反面')+'，第 '+(done)+' 针完成，第 '+active+' 孔。">'
    +'<defs><clipPath id="art"><rect width="100" height="140"/></clipPath><pattern id="cloth" width="1.8" height="1.5" patternUnits="userSpaceOnUse"><path d="M0 .3h1.8M.4 0v1.5" fill="none" stroke="#c6d4bf" opacity=".14" stroke-width=".12"/></pattern><filter id="shadow" x="-30%" y="-20%" width="170%" height="160%"><feGaussianBlur stdDeviation="4"/></filter></defs>';
   const text=(a,b,s,size=10,anchor='middle',fill='#536259')=>'<text x="'+a+'" y="'+b+'" text-anchor="'+anchor+'" font-family="Noto Sans CJK SC,sans-serif" font-size="'+size+'" fill="'+fill+'">'+s+'</text>';
   v+='<rect x="'+(x+4)+'" y="'+(y+6)+'" width="'+(w+1)+'" height="'+(h+1)+'" fill="#62695b" opacity=".30" filter="url(#shadow)"/>';
   for(let j=4;j>=1;j--)v+='<rect x="'+(x+j*.55)+'" y="'+(y+j*.95)+'" width="'+w+'" height="'+h+'" fill="'+(j%2?'#f4edda':'#a8a694')+'" stroke="#807f71" stroke-width=".4"/>';
   v+='<g transform="translate('+x+' '+y+') scale('+(w/100)+' '+(h/140)+')">'+coverArt(front,right)+'</g>';
   const spineEdge=right?x+w:x;
   v+='<path d="M'+(spineEdge-si*2)+' '+y+'v'+h+'" stroke="#b1b6a1" opacity=".45"/>';
   const dimensionX=right?x-24:x+w+24;
   v+='<path d="M'+dimensionX+' '+(y+1)+'v'+(h-2)+'m-3 0h6M'+(dimensionX-3)+' '+(y+1)+'h6" stroke="#919584" fill="none" stroke-width=".7"/>';
   v+='<text transform="translate('+(dimensionX+(right?-6:12))+' '+(y+h/2)+') rotate(-90)" text-anchor="middle" font-family="monospace" fill="#536259" font-size="10">'+p.height+' mm</text>';
   v+=text(x+w/2,y-12,'天头',10)+text(x+w/2,y+h+19,'地脚',10);
   function stroke(s,preview){
     if(s.plane!==face)return '';
     const coords=[project(s.from),project(s.to)],d=dPath(coords);
     return preview?'<path d="'+d+'" fill="none" stroke="#ffe7c5" stroke-width="3.4"/><path d="'+d+'" fill="none" stroke="#b34832" stroke-width="2" stroke-dasharray="4 3"/>':'<path d="'+d+'" fill="none" stroke="#ede1bc" stroke-width="3.8" stroke-linecap="round"/><path d="'+d+'" fill="none" stroke="#ac4531" stroke-width="2.5" stroke-linecap="round"/>';
   }
   for(const s of b.steps.slice(0,done))v+=s.pieces.map(q=>stroke(q,false)).join('');
   if(next)v+=next.pieces.map(q=>stroke(q,true)).join('');
   for(let i=1;i<=4;i++){
     const [hx,hy]=hole(i);
     const lx=spineEdge+si*32;
     v+='<path d="M'+(spineEdge+si*4)+' '+hy+'h'+(si*15)+'" stroke="#929584" stroke-width=".65"/>';
     v+='<circle cx="'+hx+'" cy="'+hy+'" r="2.4" fill="#1d322d" stroke="#ddceb0" stroke-width=".8"/>';
     if(i===active){v+='<circle cx="'+hx+'" cy="'+hy+'" r="5.6" fill="none" stroke="#ffe0af" stroke-width="1.4" stroke-dasharray="2.5 1.6"/><circle cx="'+lx+'" cy="'+hy+'" r="8" fill="#a43c29"/>';}
     v+=text(lx,hy+3.45,''+i,10,'middle',i===active?'#fff8e6':'#536259');
   }
   if(!done&&front){
     const [hx,hy]=hole(2),a=hx-si*21;
     v+='<path d="M'+hx+' '+hy+'l'+(-si*20)+' -29" stroke="#fff2d7" stroke-width="2.1"/><ellipse cx="'+a+'" cy="'+(hy-29)+'" rx="1.5" ry="2.7" fill="none" stroke="#eee1c6" transform="rotate('+(-si*33)+' '+a+' '+(hy-29)+')"/><path d="M'+a+' '+(hy-30)+'q'+(-si*5)+' -17 '+(-si*20)+' -15t'+(-si*21)+' -7" fill="none" stroke="#e6a88f" stroke-width="1.7"/>';
   }
   return v+'</svg>';
 }
 root.showPlate=plate;
})(globalThis);
