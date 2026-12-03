'use strict';
const Paper=(()=>{
  const esc=s=>String(s).replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&apos;'}[c]));
  function sheet(p,r){
    const parts=[['SLEEVE CAP',r.cap],['ARMSCYE',r.arm]];
    const width=Math.ceil(Math.max(100,...parts.map(([,s])=>s.extent[2]-s.extent[0]+24)));
    let y=17;
    const body=parts.map(([label,s],idx)=>{
      const [x0,y0,,y1]=s.extent,tx=12-x0,ty=y+8-y0;
      const titleY=y;
      y+=y1-y0+25;
      const marks=s.marks.map((m,i)=>{
        const [x,v]=s.vertices[m];
        return '<g transform="translate('+x+' '+v+')"><circle r="1.2" fill="white" stroke="black" stroke-width=".3"/><text y="-2" font-size="3">'+(i+1)+'</text></g>';
      }).join('');
      return '<text x="12" y="'+titleY+'" font-size="3.3">'+label+'</text><g transform="translate('+tx+' '+ty+')"><path data-seam="'+idx+'" d="'+s.d+'" fill="none" stroke="black" stroke-width=".35"/>'+marks+'</g>';
    }).join('');
    const stationText=p.stations.map((n,i)=>'<text x="12" y="'+(y+5*i)+'" font-size="3">'+(i+1)+' · '+esc(n)+'</text>').join('');
    const sy=y+p.stations.length*5+4, height=Math.ceil(sy+13);
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'mm" height="'+height+'mm" viewBox="0 0 '+width+' '+height+'"><title>'+esc(p.name)+'</title><g font-family="sans-serif"><text x="12" y="8" font-size="3.6">Stitching lines · 1:1</text>'+body+stationText+'<path d="M12 '+sy+'v3m0 -1.5h50m0 -1.5v3" fill="none" stroke="black" stroke-width=".35"/><text x="12" y="'+(sy+7)+'" font-size="3">50 mm · Print at 100%</text></g></svg>';
  }
  return {esc,sheet};
})();
if(typeof module!=='undefined')module.exports=Paper;
