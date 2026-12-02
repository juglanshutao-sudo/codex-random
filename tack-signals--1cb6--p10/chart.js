const Chart = (() => {
 const X=x=>76+55*x, Y=y=>91+43*y;
 const sea="#abd2c8", ink="#274f4e", ivory="#f5edd7", scarlet="#b93625";
 const shores=[
  "M-22 -22H418L401 -3 369 7 347 7 321 18 301 17 278 28 259 29 250 38 227 32 204 36 178 35 168 48 148 45 126 63 108 60 90 83 73 80 56 104 45 105 27 125 11 122 -8 146Z",
  "M878 211 860 224 850 238 839 236 833 252 816 256 809 277 791 280 786 300 772 311 764 327 752 334 745 351 728 349 707 370 688 374 674 390 658 388 641 407 622 407 610 424 581 422 560 440 525 451H878Z"
 ];
 function shoresArt(){
   return shores.map(d=>{
     let rings="";
     for(let i=6;i>=1;i--) rings+='<path d="'+d+'" fill="none" stroke="'+(i%2?'#c5e0d4':'#96c2b7')+'" stroke-width="'+(i*13)+'" stroke-linejoin="round"/>';
     return rings+'<path d="'+d+'" fill="#ddd3ac" stroke="#54786a" stroke-width="2"/><path d="'+d+'" fill="url(#shoreHatch)" stroke="none"/>';
   }).join("");
 }
 function compass(){
   return '<g transform="translate(765 71)" stroke="'+ink+'"><circle r="25" fill="none" stroke-width=".8"/><circle r="18" fill="none" stroke-width=".6"/>'+
   Array.from({length:8},(_,i)=>'<g transform="rotate('+45*i+')"><path d="M0 -'+(i%2?19:29)+' 4 0 0 3Z" fill="'+ink+'"/><path d="M0 -'+(i%2?19:29)+' -4 0 0 3Z" fill="'+ivory+'"/></g>').join("")+'<text y="-34" text-anchor="middle" fill="'+ink+'" stroke="none" class="chart-label">N</text></g>';
 }
 function ship(b,i) {
   const x=X(b.x),y=Y(b.y), rot={E:0,N:-30,S:30}[b.heading];
   const color=i===0?scarlet:ink;
   return '<g transform="translate('+x+' '+y+') rotate('+rot+')"><path d="M-18 -5q-12 -5 -21 -1m21 13q-14 5 -23 0" fill="none" stroke="#f5f1dc" stroke-width="2"/><path d="M-19 -8Q3 -15 22 0 4 15 -19 8Q-23 0 -19 -8Z" fill="'+color+'" stroke="'+ivory+'" stroke-width="2"/><path d="M-13 -6 12 -1 -11 5Z" fill="'+ivory+'"/><path d="M-9 -2 11 -1 -7 2Z" fill="'+(i?'#80b5a8':'#e89b63')+'"/></g>';
 }
 function gate(g,i,leg){
   const x=X(g.x), a=Y(g.y-1.5), b=Y(g.y+1.5), active=leg===i;
   const c=active?scarlet:ink;
   const label=i===2?"FINISH":"M"+(i+1);
   return '<g><path d="M'+x+' '+a+'V'+b+'" fill="none" stroke="'+c+'" stroke-width="2.4" stroke-dasharray="5 5"/>'+
   [a,b].map(y=>'<g transform="translate('+x+' '+y+')"><ellipse cy="4" rx="9" ry="3" fill="#688f82"/><path d="M-6 2 -4 -6 0 -10 4 -6 6 2Q0 7 -6 2Z" fill="'+ivory+'" stroke="'+c+'" stroke-width="1.4"/><path d="M-4 -6 4 -6 5 -2 -5 -2Z" fill="'+c+'"/></g>').join("")+
   '<g class="gate-badge '+(i===2?'finish':'')+'"><rect x="'+(x+9)+'" y="'+(a-11)+'" width="'+(i===2?57:32)+'" height="20" fill="'+(active?c:ivory)+'" stroke="'+c+'"/><text x="'+(x+14)+'" y="'+(a+3)+'" class="chart-label" fill="'+(active?ivory:c)+'">'+label+'</text></g></g>';
 }
 function render(state, frames=[], queue=[], desc="Race chart",ghost=null){
   const gates=Regatta.course(state.seed), boats=state.boats;
   let grid="";
   for(let i=0;i<=12;i++)grid+='<path d="M'+X(i)+' 47V398"/>';
   for(let i=0;i<=6;i++)grid+='<path d="M34 '+Y(i)+'H789"/>';
   const points=[[X(0),Y(3.5)],...gates.map(g=>[X(g.x),Y(g.y)])].map(p=>p.join(",")).join(" ");
   const tracks=boats.map((_,i)=>{
     const path=[Regatta.start(state.seed).boats[i],...frames.map(f=>f.state.boats[i])].map(b=>X(b.x)+","+Y(b.y)).join(" ");
     return '<polyline fill="none" stroke="'+(i?ink:scarlet)+'" stroke-width="3" opacity=".8" stroke-dasharray="'+(i?"4 3":"9 3")+'" points="'+path+'"/>';
   }).join("");
   let wake="";
   if(ghost){
     const path=[Regatta.start(state.seed).boats[0],...ghost.map(f=>f.state.boats[0])], last=path.at(-1);
     const coords=path.map(p=>X(p.x)+","+Y(p.y)).join(" ");
     wake='<polyline points="'+coords+'" fill="none" stroke="#f5efd5" stroke-width="6"/><polyline points="'+coords+'" fill="none" stroke="#86580a" stroke-width="3.3" stroke-dasharray="3 5"/><ellipse cx="'+X(last.x)+'" cy="'+Y(last.y)+'" rx="27" ry="18" fill="none" stroke="#86580a" stroke-width="2.5" stroke-dasharray="4 3"/>';
   }
   let projection="",peek=boats[0];
   for(let i=0;i<queue.length && peek.leg<3;i++){
     const p=Regatta.aim(peek,queue[i],Regatta.wind(state.seed,state.beat+i),gates).boat;
     projection+='<path d="M'+X(peek.x)+' '+Y(peek.y)+' L'+X(p.x)+' '+Y(p.y)+'" stroke="'+scarlet+'" stroke-width="3" stroke-dasharray="4 4"/><circle cx="'+X(p.x)+'" cy="'+Y(p.y)+'" r="'+(i?11:8)+'" fill="'+ivory+'" stroke="'+scarlet+'" stroke-width="2"/><text x="'+X(p.x)+'" y="'+(Y(p.y)+4)+'" text-anchor="middle" font-size="12" fill="'+scarlet+'">'+(i+1)+'</text>';
     peek=p;
   }
   let waves="";
   for(let i=0;i<52;i++){const x=(i*149+23)%839,y=(i*i*29+37*i+31)%435;waves+='<path d="M'+x+' '+y+'q5 2 11 0t12 0" fill="none" stroke="#d6e6d7" stroke-width="1.5"/>';}
   return '<title>'+desc+'</title><defs><pattern id="shoreHatch" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M-2 7 7 -2M4 10 10 4" stroke="#b7ad8b" stroke-width=".8"/></pattern></defs><rect width="852" height="444" fill="'+sea+'"/>'+waves+shoresArt()+
   '<g stroke="#719e94" stroke-width=".7" stroke-dasharray="2 5">'+grid+'</g><rect x="12" y="12" width="828" height="420" fill="none" stroke="#739c8e" stroke-width=".7"/>'+
   '<text x="29" y="39" class="chart-italic" fill="#526652">Capstan Point</text><text x="789" y="414" text-anchor="end" class="chart-italic" fill="#526652">Low Water Head</text>'+compass()+
   '<polyline points="'+points+'" fill="none" stroke="#f4eed7" stroke-width="5" opacity=".85"/><polyline points="'+points+'" fill="none" stroke="#739f93" stroke-width="1.2" stroke-dasharray="6 5"/>'+
   gates.map((g,i)=>gate(g,i,boats[0].leg)).join("")+wake+tracks+projection+ship(boats[1],1)+ship(boats[0],0)+
   '<g transform="translate(30 409)" fill="'+ink+'"><path d="M0 0h55m-55 -4v7m55 -7v7" stroke="'+ink+'" stroke-width="1.5"/><text x="66" y="4" class="map-note">1 COLUMN</text></g>';
 }
 return {render};
})();
