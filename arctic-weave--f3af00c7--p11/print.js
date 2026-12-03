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
  function inkIndex(tile,color,order){
    return color==='age'?Math.min(3,Math.floor((tile.born-1)*4/order)):directions.indexOf(tile.dir);
  }
  function plate(s,{phase,palette,color,layer,seed}) {
    const colors=palettes[palette].ink, size=480, unit=432/(s.order*2), paper='#fcf8ec';
    const tiles=visible(s,phase);
    const registration='M10 16h10m-5 -5v10 M460 16h10m-5 -5v10 M10 464h10m-5 -5v10 M460 464h10m-5 -5v10';
    // The carved line is an actual window in the ink. Object-bounding-box clips
    // use tile-relative coordinates so both long and short edges stay aligned.
    const cuts={
      h:'M0 0H1V1H0Z M.12 .443H.88V.557H.12Z',
      v:'M0 0H1V1H0Z M.443 .12H.557V.88H.443Z'
    };
    let groups='';
    for(let i=0;i<4;i++){
      if(layer!=='all' && Number(layer)!==i)continue;
      const prefix='cut-'+i+'-';
      const clips=Object.entries(cuts).map(([axis,d])=>
        '<clipPath id="'+prefix+axis+'" clipPathUnits="objectBoundingBox"><path clip-rule="evenodd" d="'+d+'"/></clipPath>').join('');
      let blocks='';
      for(const d of tiles){
        if(inkIndex(d,color,s.order)!==i)continue;
        const h=W.horizontal(d),axis=h?'h':'v';
        blocks+='<rect data-id="'+d.id+'" data-born="'+d.born+'" data-dir="'+d.dir+'" x="'+d.x+'" y="'+d.y+'" width="'+(h?2:1)+'" height="'+(h?1:2)+'" clip-path="url(#'+prefix+axis+')"/>';
      }
      groups+='<g data-plate="'+i+'" fill="'+colors[i]+'"><defs>'+clips+'</defs>'+
        '<path fill="none" stroke="'+colors[i]+'" stroke-width=".7" d="'+registration+'"/>'+
        '<g transform="translate('+size/2+' '+size/2+') scale('+unit+')">'+blocks+'</g></g>';
    }
    const desc=escape(seed)+' · '+stages[phase]+' · '+palettes[palette].name+' · '+(color==='age'?'出生阶':'方向');
    return '<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="180mm" viewBox="0 0 480 480" role="img" aria-labelledby="ptitle pdesc"><title id="ptitle">冬线 · 第 '+s.order+' 阶</title><desc id="pdesc">'+desc+'</desc><metadata>'+escape(JSON.stringify({order:s.order,phase,palette,color,layer,seed}))+'</metadata>'+(layer==='all'?'<rect width="480" height="480" fill="'+paper+'"/>':'')+groups+'</svg>';
  }
  return {palettes,directions,stages,visible,inkIndex,plate};
})();
if(typeof module!=='undefined')module.exports=Press;
