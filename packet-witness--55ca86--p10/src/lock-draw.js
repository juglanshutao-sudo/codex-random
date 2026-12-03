"use strict";
const LockDraw=(()=>{
  const {stock,marks}=PaperLock;
  const ink="#274b3c",red="#a4422d";
  function glyph(x,y,s,r=1.35){
    return s==="○"?'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="none" stroke="'+red+'" stroke-width=".45"/>':
      '<path d="M'+x+' '+(y-r)+'l'+r+' '+(2*r)+'h-'+(2*r)+'z" fill="none" stroke="'+red+'" stroke-width=".45"/>';
  }
  function topPlate(r){
    const x=r.windowX,tip=r.tipX,butt=tip===98?52:98,step=tip>butt?1:-1;
    const paper=r.top==="L−"?"#ecd9ad":"#bbd4c1";
    const start='<svg class="plate" xmlns="http://www.w3.org/2000/svg" viewBox="39 -7 74 76" role="img" aria-label="模拟穿带：顶层 '+r.top+'，窗见 '+r.window+'，箭尖朝'+(step===1?"东":"西")+'">';
    return start+'<rect x="50" y="0" width="50" height="60" fill="'+paper+'" stroke="'+ink+'" stroke-width=".5"/>'+
    '<g font-family="monospace" font-size="3" fill="'+ink+'"><text x="52" y="6">↑ N</text><text x="91" y="6">'+r.top+'</text><text x="50" y="65">50</text><text x="94" y="65">100</text></g>'+
    '<path d="M'+butt+' 29H'+(tip-3*step)+'L'+tip+' 33l'+(-3*step)+' 4H'+butt+'Z" fill="none" stroke="#52685b" stroke-width=".5" stroke-dasharray="1 1"/>'+
    '<rect x="65" y="29" width="20" height="8" fill="#a76f46" stroke="'+ink+'" stroke-width=".4"/>'+
    '<rect x="'+(x-2)+'" y="31" width="4" height="4" fill="'+paper+'" stroke="'+ink+'" stroke-width=".3"/>'+glyph(x,33,r.window)+
    '<path d="M65 28v10m20 -10v10" stroke="'+ink+'" stroke-width=".65"/></svg>';
  }
  function template(){
    let s='<svg class="stock" xmlns="http://www.w3.org/2000/svg" width="150mm" height="60mm" viewBox="0 0 150 60" aria-label="双缝锁带纸样；墨记描至背面"><rect x=".125" y=".125" width="149.75" height="59.75" fill="#faf8ed" stroke="'+ink+'" stroke-width=".25"/><path d="M50 0v60 M100 0v60" stroke="'+ink+'" stroke-width=".3" stroke-dasharray="1 1"/>';
    for(const x of [15,35,65,85,115,135])s+='<path d="M'+x+' 28v10" stroke="#151d16" stroke-width=".55"/>';
    for(const p of marks)s+=glyph(p.x,33,p.symbol);
    for(const [i,t] of ["L+","M+","R+"].entries())s+='<text x="'+(25+i*50)+'" y="13" text-anchor="middle" font-size="5" fill="'+ink+'">'+t+' ↑</text>';
    return s+'</svg>';
  }
  function band(){
    return '<svg class="stock" xmlns="http://www.w3.org/2000/svg" width="48mm" height="11mm" viewBox="-1 -1.5 48 11"><path d="M0 0H43L46 4l-3 4H0Z" fill="#dac19c" stroke="'+ink+'" stroke-width=".25"/><rect x="26" y="2" width="4" height="4" fill="white" stroke="'+ink+'" stroke-width=".25"/><path d="M13 0v8m20 -8v8" stroke="'+red+'" stroke-width=".25" stroke-dasharray="1 1"/></svg>';
  }
  return {topPlate,template,band};
})();
