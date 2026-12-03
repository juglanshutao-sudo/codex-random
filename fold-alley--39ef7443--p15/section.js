'use strict';
const AlleySection=(()=>{
  const {pose,fmt,esc,validate}=typeof module!=='undefined'?require('./core'):Alley;
  function measure(b,angle) {
    const p=pose(b,angle);
    const length=(a,c)=>Math.hypot(a[0]-c[0],a[1]-c[1]);
    return {...p, rise:p.ridge[1], offset:p.ridge[0],
      rear:Math.min(p.back[0],p.foot[0]), front:Math.max(p.foot[0],p.ridge[0]),
      topLength:length(p.back,p.ridge), faceLength:length(p.ridge,p.foot),
      valley:180-angle, mountain:angle-180};
  }
  const number=n=>String(Number(n.toFixed(2)));
  const signed=n=>(n>0?'+':'')+number(n);
  const map=([y,z])=>[128+y,124-z];
  const coords=p=>p.map(fmt).join(' ');
  function svg(s,id,report=false) {
    validate(s);const b=s.buildings.find(v=>v.id===id);
    if(!b)throw Error('Select a building for its side section.');
    const m=measure(b,s.angle),O=[0,0],A=m.foot,B=m.back,C=m.ridge;
    const path=(p,color,w,dash='')=>'<path d="M '+p.map(v=>coords(map(v))).join(' L ')+'" stroke="'+color+'" stroke-width="'+w+'" fill="none" stroke-linecap="round" stroke-linejoin="round"'+(dash?' stroke-dasharray="'+dash+'"':'')+'/>';
    const txt=(x,y,text,style='')=>'<text x="'+fmt(x)+'" y="'+fmt(y)+'" '+style+'>'+esc(text)+'</text>';
    const street=s.title, label=b.name+' · '+s.angle+'°';
    const height=report?190:146;
    let out='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 '+height+'" width="256mm" height="'+height+'mm" role="img" aria-label="'+esc(label)+'"><title>'+esc(street+' / '+label)+'</title><desc>Side section in millimetres. Orange top and facade meet at the ridge. The dashed semicircle traces the ridge from closed to flat.</desc><rect width="256" height="'+height+'" fill="#f2f1e5"/><g font-family="sans-serif" font-size="3.7" fill="#485443">';
    // The section has the same origin and scale for every angle and building.
    for(let z=20;z<=100;z+=20){
      out+=path([[-105,z],[105,z]],'#d5d9c9',.28)+txt(18,125.3-z,z,'text-anchor="end"');
    }
    for(let y=-100;y<=100;y+=20){
      out+=path([[y,0],[y,106]],y===0?'#a0ab99':'#d5d9c9',.28)+txt(128+y,132,y,'text-anchor="middle"');
    }
    out+=txt(15,10,'Height (mm)')+txt(128,142,'Position from spine (mm)','text-anchor="middle"');
    out+=path([[-105,0],[105,0]],'#a2ab99',.4);
    const orbit=Array.from({length:91},(_,i)=>pose(b,i*2).ridge);
    out+=path(orbit,'#9d7358',.65,'1.2 1.4');
    out+=path([O,A],'#89907e',.65,'1 1.6')+path([O,B],'#89907e',.65,'1 1.6');
    out+=path([[105,0],A],'#456251',1.1)+path([B,[105*m.uy,105*m.uz]],'#456251',1.1);
    out+=path([B,C,A],'#9f452b',1.4);
    const marks=[['Spine',O,'#394d41'],['Back hinge',B,'#526b59'],['Foot hinge',A,'#526b59'],['Ridge',C,'#a13f26']];
    for(const [name,p,color] of marks){
      const [x,y]=map(p);
      out+='<circle data-point="'+name+'" data-y-mm="'+fmt(p[0])+'" data-z-mm="'+fmt(p[1])+'" cx="'+fmt(x)+'" cy="'+fmt(y)+'" r="'+(name==='Ridge'?1.9:1.3)+'" fill="'+color+'"><title>'+name+' ('+number(p[0])+', '+number(p[1])+') mm</title></circle>';
    }
    if(report){
      const fitted=t=>t.length>48?' textLength="225" lengthAdjust="spacingAndGlyphs"':'';
      out+=txt(12,151,street,'font-weight="bold"'+fitted(street))+txt(12,157,label,fitted(label));
      out+=txt(12,164,'Ridge rise '+number(m.rise)+' mm   /   Ridge position '+signed(m.offset)+' mm   /   Strip range '+signed(m.rear)+' to '+signed(m.front)+' mm');
      out+=txt(12,170,'Top '+number(m.topLength)+' mm   /   Facade '+number(m.faceLength)+' mm   /   Valley '+signed(m.valley)+'°   /   Mountain '+signed(m.mountain)+'° (flat = 0°)');
      out+=txt(12,177,'Orange: inverted strip. Green: intact pages. Dashed arc: ridge trajectory. Dotted lines: spine references.');
      out+=txt(12,183,'Section at 1:1 when printed at actual size. The cut sheet is a separate A4 export.');
    }
    return out+'</g></svg>';
  }
  function csv(s,id){
    validate(s);const b=s.buildings.find(v=>v.id===id);
    if(!b)throw Error('Select a building for its measurements.');
    const rows=[['opening_deg','back_y_mm','back_z_mm','ridge_y_mm','ridge_z_mm','foot_y_mm','foot_z_mm','rear_extent_mm','front_extent_mm','valley_deg','mountain_deg','top_length_mm','facade_length_mm']];
    for(let angle=0;angle<=180;angle++){
      const m=measure(b,angle);
      rows.push([angle,...m.back,...m.ridge,...m.foot,m.rear,m.front,m.valley,m.mountain,m.topLength,m.faceLength].map(fmt));
    }
    return rows.map(r=>r.join(',')).join('\r\n')+'\r\n';
  }
  return {measure,svg,csv,number,signed};
})();
if(typeof module!=='undefined')module.exports=AlleySection;
