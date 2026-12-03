"use strict";
function paintBoard(svg,level,state,pivot,preview) {
  const fixed=state[pivot==="T"?0:1];
  const u=64,cols=level.rows[0].length,rows=level.rows.length;
  const wood=["#d4a373","#dbad7c","#d6a274","#dbaa79","#d0a077"];
  let body='<defs><linearGradient id="lid" x2=".7" y2="1"><stop stop-color="#634452"/><stop offset=".62" stop-color="#392435"/><stop offset="1" stop-color="#201c29"/></linearGradient><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M-2 2L2 -2M0 7L7 0M5 9L9 5" stroke="#953b34" stroke-width="2"/></pattern></defs>';
  const rect=(x,y,w,h,attrs)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" '+attrs+'/>';
  for(let y=0;y<rows;y++) for(let x=0;x<cols;x++) {
    const X=x*u,Y=y*u,index=x+cols*y;
    body+=rect(X,Y,u,u,'fill="'+wood[(index*11+Math.floor(index/3))%wood.length]+'" stroke="#a07960" stroke-width="1.6"');
    for(let k=0;k<3;k++){
      const yy=Y+7+(index*13+k*17)%49;
      const xx=X+2+(index*17+k*7)%19;
      body+='<path d="M'+xx+' '+yy+'q11 -2 23 0t15 0" stroke="#895d40" opacity=".2" fill="none" stroke-width=".9"/>';
    }
    if(level.rows[y][x]==="#"){
      body+=rect(X+2,Y+3,60,59,'fill="#966e59" stroke="#714e49" stroke-width="1.5"');
      body+=rect(X+5,Y+6,54,52,'fill="#bd9880" stroke="#79594e" stroke-width="1"');
      body+='<g transform="translate('+(X+7)+' '+(Y+4)+') scale(.5)">'+StageArt.drawing(level.art)+'</g>';
    }
  }
  for(const [i,[x,y]] of level.goal.entries()){
    const X=x*u,Y=y*u;
    body+=rect(X+3,Y+3,58,58,'rx="5" fill="#4f7568" stroke="#f5e6be" stroke-width="2.6" stroke-dasharray="5 4"');
    if(!i)body+='<circle cx="'+(X+32)+'" cy="'+(Y+32)+'" r="10" fill="none" stroke="#f4d99e" stroke-width="4"/>';
    else {
      body+=rect(X+16,Y+21,32,22,'fill="#ecd9b6"');
      for(let j=1;j<6;j++)body+=rect(X+16+j*5,Y+21,1,22,'fill="#526b60"');
      for(const j of [1,2,4,5])body+=rect(X+14+j*5,Y+20,3.5,12,'fill="#526b60"');
    }
  }
  if(preview){
    for(const [x,y] of preview.sweep)body+=rect(x*u+3,y*u+3,58,58,'fill="#fbd46c" fill-opacity=".22" stroke="#cc741f" stroke-width="3"');
    for(const [x,y] of preview.blocked)body+=rect(x*u+3,y*u+3,58,58,'fill="url(#hatch)" stroke="#a12a30" stroke-width="4"');
  }
  const [[tx,ty],[kx,ky]]=state;
  const a=Math.atan2(ky-ty,kx-tx)*180/Math.PI;
  body+='<g transform="translate('+(u*(tx+.5))+' '+(u*(ty+.5))+') rotate('+a+')">';
  body+='<path d="M-23 1Q-25 -17 -13 -22Q1 -29 20 -18Q31 -11 44 -14L73 -19Q82 -21 83 -13V21Q82 25 74 25H-6Q-20 24 -23 10Z" fill="#673d32" opacity=".65" transform="translate(1 4)"/>'+
    '<path d="M-23 1Q-25 -17 -13 -22Q1 -29 20 -18Q31 -11 44 -14L73 -19Q82 -21 83 -13V21Q82 25 74 25H-6Q-20 24 -23 10Z" fill="url(#lid)" stroke="#251924" stroke-width="2.7"/>'+
    '<path d="M-17 0Q-19 -19 -6 -20Q9 -23 22 -15Q34 -9 50 -13L58 -15V18H-3Q-14 16 -17 5" fill="none" stroke="#d1a174" stroke-width="1.2"/>'+
    '<circle cx="0" cy="0" r="6" fill="#eabc77" stroke="#3e2938" stroke-width="2"/>'+
    '<rect x="62" y="-15" width="15" height="35" fill="#f5e7c8" stroke="#190f20"/>';
  for(let i=1;i<10;i++)body+=rect(62,-15+i*3.5,15,.7,'fill="#715d58"');
  for(const i of [1,2,4,5,6,8,9])body+=rect(62,-16+i*3.5,9,1.7,'fill="#2a1e29"');
  body+='</g>';
  // Keep the pin upright as the keyboard turns. The lower ring leaves keys visible.
  const px=(fixed[0]+.5)*u,py=(fixed[1]+.5)*u;
  body+='<g data-pin="'+position(fixed)+'" transform="translate('+px+' '+py+')"><circle r="17" fill="none" stroke="#3c2831" stroke-width="6"/><circle r="17" fill="none" stroke="#ffe3a2" stroke-width="3"/><rect x="-25" y="-31" width="22" height="19" rx="4" fill="#503041" stroke="#ffe3a2" stroke-width="1.5"/><text x="-14" y="-17" text-anchor="middle" fill="#fff3cf" font-size="13" font-weight="bold">轴</text></g>';
  // Coordinates sit outside the playing area, like rehearsal spike marks.
  const text=(x,y,value)=>'<text x="'+x+'" y="'+y+'" text-anchor="middle" fill="#d1b6a0" font-family="Georgia,serif" font-size="13">'+value+'</text>';
  for(let x=0;x<cols;x++)body+=text((x+.5)*u,-7,String.fromCharCode(65+x));
  for(let y=0;y<rows;y++)body+=text(-10,(y+.5)*u+4,y+1);
  svg.setAttribute("viewBox",[-22,-23,cols*u+32,rows*u+32].join(" "));
  svg.setAttribute("aria-label",level.title+"；琴尾 "+position(state[0])+"、琴键 "+position(state[1])+"。固定"+(pivot==="T"?"琴尾":"琴键")+position(fixed)+"。目标琴尾 "+position(level.goal[0])+"、琴键 "+position(level.goal[1])+"。");
  // Each mounted board owns its paint definitions; the live and study boards can coexist.
  svg.innerHTML=body.replaceAll('id="lid"','id="'+svg.id+'-lid"')
    .replaceAll('url(#lid)','url(#'+svg.id+'-lid)')
    .replaceAll('id="hatch"','id="'+svg.id+'-hatch"')
    .replaceAll('url(#hatch)','url(#'+svg.id+'-hatch)');
}
function position([x,y]){return String.fromCharCode(65+x)+(y+1);}
