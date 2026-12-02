'use strict';
const Press = (() => {
  const W=typeof module==='undefined'?Weave:require('./weave.js');
  const palettes={
    fjord:{name:'海峡',ink:['#244954','#268b86','#df5938','#dca35a']},
    lichen:{name:'苔原',ink:['#293929','#62854c','#be9540','#cb6446']},
    indigo:{name:'靛蓝',ink:['#182e4e','#427985','#7e9699','#b6a98b']}
  };
  const directions=['N','E','S','W'], stages={cut:'消碰',move:'滑移',fill:'填充'};
  const escape=s=>String(s).replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&apos;'}[c]));
  function visible(s,phase){return phase==='cut'?s.kept:phase==='move'?s.moved:s.full;}
  function plate(s,{phase,palette,color,layer,seed}) {
    const colors=palettes[palette].ink, size=480, unit=432/(s.order*2), paper='#fcf8ec';
    const ages=d=>Math.min(3,Math.floor((d.born-1)*4/s.order));
    const tiles=visible(s,phase);
    let groups='';
    for(let i=0;i<4;i++){
      if(layer!=='all' && Number(layer)!==i)continue;
      let marks='',blocks='';
      for(const d of tiles){
        if((color==='age'?ages(d):directions.indexOf(d.dir))!==i)continue;
        const x=d.x,y=d.y,h=W.horizontal(d),w=h?2:1,b=h?1:2;
        blocks+='<rect data-id="'+d.id+'" data-born="'+d.born+'" data-dir="'+d.dir+'" x="'+x+'" y="'+y+'" width="'+w+'" height="'+b+'"/>';
        // A short incised line within each block keeps neighbouring rectangles stroke-free.
        if(h) marks+='M'+(x+0.24)+' '+(y+0.5)+'h1.52';
        else marks+='M'+(x+0.5)+' '+(y+0.24)+'v1.52';
      }
      groups+='<g data-plate="'+i+'" fill="'+colors[i]+'">'+blocks+'<path d="'+marks+'" fill="none" stroke="'+paper+'" stroke-opacity=".70" stroke-width=".115" stroke-linecap="round"/></g>';
    }
    const desc=escape(seed)+' · '+stages[phase]+' · '+palettes[palette].name+' · '+(color==='age'?'出生阶':'方向');
    return '<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="180mm" viewBox="0 0 480 480" role="img" aria-labelledby="ptitle pdesc"><title id="ptitle">冬线 · 第 '+s.order+' 阶</title><desc id="pdesc">'+desc+'</desc><metadata>'+escape(JSON.stringify({order:s.order,phase,palette,color,layer,seed}))+'</metadata><rect width="480" height="480" fill="'+paper+'"/><path d="M10 16h10m-5 -5v10 M460 16h10m-5 -5v10 M10 464h10m-5 -5v10 M460 464h10m-5 -5v10" fill="none" stroke="#6e756c" stroke-width=".7"/><g transform="translate('+size/2+' '+size/2+') scale('+unit+')">'+groups+'</g></svg>';
  }
  return {palettes,directions,stages,visible,plate};
})();
if(typeof module!=='undefined')module.exports=Press;
