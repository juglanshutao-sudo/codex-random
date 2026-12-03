/* Shared scenic plate. The countable ink is always Parade.assemble(). */
(function(host){
  const P=host.Parade;
  const top=94, H=190;
  function landscape(key) {
    const E=P.editions[key], n=E.modules.length+1,w=n*P.pitch;
    const marks=[],night=key==="lantern";
    const shape=(tag,color,coords,width=0)=>marks.push({tag,color,coords,width,id:"land-"+marks.length});
    const poly=(color,points)=>shape("polygon",color,points);
    const ln=(color,width,points)=>shape("polyline",color,points,width);
    const sky=night?"#d5ddc9":"#f1daba",distant=night?"#a9c3b6":"#d8c7ae", mid=night?"#80a798":"#b2c3ae",wood=night?"#486c64":"#648177";
    poly(sky,[[0,0],[w,0],[w,H],[0,H]]);
    const sun=[];
    // One quarter-circle in thousandths of a grid unit. Integer rotations keep
    // independently generated SVG files byte-identical across math libraries.
    const arc=[0,1862,3707,5515,7271,8957,10556,12053,13435,14687,15798,16757,17554,18182,18635,18909,19000];
    for(let q=0;q<4;q++)for(let j=0;j<16;j++){
      const a=arc[16-j],b=arc[j];
      const [x,y]=[[a,b],[-b,a],[-a,-b],[b,-a]][q];
      sun.push([(w*180+x)/1000,(29000+y)/1000]);
    }
    poly(night?"#edd396":"#cb7354",sun);
    poly(distant,[[0,78],[w*.11,62],[w*.2,65],[w*.33,39],[w*.45,63],[w*.55,49],[w*.71,78],[w*.83,44],[w*.92,51],[w,31],[w,H],[0,H]]);
    poly(mid,[[0,99],[w*.16,84],[w*.26,90],[w*.41,68],[w*.5,81],[w*.65,54],[w*.73,70],[w*.83,61],[w,79],[w,H],[0,H]]);
    poly(night?"#b7cdbb":"#c7d4be",[[0,110],[w,92],[w,H],[0,H]]);
    for(let i=0;i<48;i++){
      const x=(i*79+9)%w,y=99+((i*13)%73);
      ln(mid,.55,[[x,y],[Math.min(w,x+4+i%13),y-.5]]);
    }
    for(let i=0;i<24;i++){
      const x=(i*47+13)%w,y=(i*19+4)%82;
      ln(night?"#a7bbae":"#d5be9f",.48,[[x,y],[x-2.4,y+4]]);
    }
    // An inclined timber quay, tied to the fixed lower band.
    let y=top+E.modules.reduce((a,k)=>a+P.height[k],0);
    const steps=[[0,y]];
    for(let i=0;i<n;i++){
      steps.push([(i+1)*P.pitch,y]);
      if(i<E.modules.length){y-=P.height[E.modules[i]];steps.push([(i+1)*P.pitch,y]);}
    }
    poly(wood,[...steps,[w,H],[0,H]]);
    ln(night?"#315650":"#49685f",1.3,steps);
    for(let i=0;i<n;i++){
      const y=steps[i*2][1];
      ln(night?"#abc2ac":"#adc2ad",.6,[[i*64+2,y+3],[(i+1)*64-4,y+3]]);
      for(let k=0;k<3;k++)ln(night?"#3c6058":"#526f64",.55,[[i*64+5+k*18,y+6],[i*64+12+k*18,y+6]]);
    }
    return marks;
  }
  function svg(key,phase,{proof=false,focus=-1,patch=P.editions[key].target}={}){
    const E=P.editions[key],n=E.modules.length+1,w=n*P.pitch, landscapeMarks=landscape(key);
    let out='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' '+H+'" role="img" aria-label="'+E.title+'游行，第'+(phase+1)+'站">'+landscapeMarks.map(s=>P.mark(s)).join("");
    const marks=P.assemble(key,phase,patch);
    for(const side of ["U","L"]){
    out+='<g data-band="'+side+'">';
    for(const s of marks.filter(m=>m.side===side)){
      const active=focus<0 || s.i===focus;
      const color=proof?(s.side==="U"?"#a73525":"#194f61"):s.color;
      out+=P.mark({...s,color},'transform="translate(0 '+top+')" data-source="'+s.side+s.i+'" data-slot="'+s.dest+'" opacity="'+(proof?(active?1:.20):1)+'"');
    }
    out+='</g>';
    }
    if(proof){
      out+='<path d="M0 '+top+'H'+w+'" stroke="#742d22" opacity=".8" stroke-width=".7" stroke-dasharray="2 2"/>';
      for(let j=0;j<n;j++){
        const label=P.labels[j];
        out+='<text x="'+(j*64+4)+'" y="'+(H-5)+'" fill="#fff8df" font-family="monospace" font-size="6">'+label+'</text>';
      }
    }
    return out+'</svg>';
  }
  host.Plate={landscape,svg,top,H};
})(typeof module==="object" && module.exports?module.exports:globalThis);
