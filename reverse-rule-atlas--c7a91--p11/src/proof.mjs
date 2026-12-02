import {sequence} from './engine.mjs';
import {palettes} from './model.mjs';
export function proof(atlas) {
  const plate=atlas.plates[atlas.active], start=atlas.time-atlas.radius, height=2*atlas.radius+1;
  const rows=sequence(plate,start,height);
  const ref=plate.reference && (atlas.view!=='plate') ? sequence(plate.reference,start,height):null;
  let changed=0;
  const pixels=rows.map((row,y)=>[...row].map((bit,x)=>{
    if(atlas.view==='source') return +ref[y][x];
    if(atlas.view==='difference'){
      if(bit===ref[y][x])return 0;
      changed++;
      return bit==='1'?2:1;
    }
    return +bit;
  }));
  return {pixels,changed,start,height,width:rows[0].length,plate};
}
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
export function printSVG(atlas, p=proof(atlas)) {
  const [past,future,paper]=palettes[atlas.palette];
  const difference=atlas.view==='difference';
  const name=atlas.view==='source'?atlas.plates[p.plate.source.plate].name:p.plate.name;
  const cw=Math.min(16,800/p.width), ch=Math.min(cw,520/p.height);
  const width=p.width*cw, height=p.height*ch;
  const paths=['',''];
  for(let y=0;y<p.height;y++){
    const row=p.pixels[y];
    for(let x=0;x<p.width;){
      const value=row[x], start=x;
      while(x<p.width&&row[x]===value)x++;
      if(value) paths[difference?value-1:Number(p.start+y>=p.plate.anchor)] += 'M'+start+' '+y+'h'+(x-start)+'v1h-'+(x-start)+'z';
    }
  }
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 '+(height+192)+'"><title>'+esc(name)+' — '+esc(atlas.view)+'</title>'+
    '<rect width="920" height="100%" fill="'+paper+'"/><g fill="#25252d"><text x="56" y="38" font-family="monospace" font-size="13">REVERSE RULE ATLAS  /  PLATE '+String(atlas.active+1).padStart(2,'0')+'</text><text x="56" y="89" font-family="Georgia,serif" font-style="italic" font-size="47">'+esc(name)+'</text><text x="864" y="83" text-anchor="end" font-family="monospace">RULE '+(atlas.view==='source'?p.plate.reference.rule:p.plate.rule)+'</text></g>'+
    '<svg x="'+(920-width)/2+'" y="116" width="'+width+'" height="'+height+'" viewBox="0 0 '+p.width+' '+p.height+'" preserveAspectRatio="none" shape-rendering="crispEdges"><path fill="'+past+'" d="'+paths[0]+'"/><path fill="'+future+'" d="'+paths[1]+'"/></svg>'+
    '<text x="56" y="'+(height+158)+'" font-family="monospace" font-size="14" fill="#25252d">'+p.width+' CELLS  /  GENERATIONS '+p.start+' TO '+(p.start+p.height-1)+'  /  '+(difference?'DIFFERENCE · REMOVED / ADDED':atlas.view==='source'?'SOURCE · PAST / FUTURE':'PLATE · PAST / FUTURE')+'</text></svg>';
}
