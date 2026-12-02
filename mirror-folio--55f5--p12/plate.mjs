import {cast,geometries,inspectContact} from './engine.mjs';
export const palettes = {
  ultramarine: {name:'Ultramarine', field:'#263676', wire:'#f3d9b5', hot:'#ff8b68', register:'#ded3b8'},
  garnet: {name:'Garnet', field:'#6c2539', wire:'#f3d5aa', hot:'#b1d9c3', register:'#efd8ba'},
  juniper: {name:'Juniper', field:'#194b42', wire:'#ecdeb4', hot:'#efa4ab', register:'#d3d8bc'}
};
const f = value => value.toFixed(3);
export function recipe(settings, steps) {
  const {geometry,angle,seed,depth,ink}=settings;
  return {format:'mirror-folio',version:1,settings:{geometry,angle,seed,depth,ink},steps};
}
export function readRecipe(value) {
  if(value?.format!=='mirror-folio' || value.version!==1) throw new Error('Choose a Mirror Folio print or settings file.');
  const s=value.settings;
  if(!s || typeof s!=='object' || Array.isArray(s)
    || typeof s.geometry!=='string' || !Object.hasOwn(geometries,s.geometry)
    || typeof s.ink!=='string' || !Object.hasOwn(palettes,s.ink)
    || !Number.isInteger(s.seed) || s.seed<0 || s.seed>4294967295
    || !Number.isInteger(s.angle) || s.angle<0 || s.angle>179
    || !Number.isInteger(s.depth) || s.depth<4 || s.depth>96
    || !Number.isInteger(value.steps) || value.steps<0 || value.steps>s.depth)
    throw new Error('The print settings are outside the supported range.');
  const {geometry,ink,seed,angle,depth}=s;
  return recipe({geometry,ink,seed,angle,depth},value.steps);
}
const coord = ([x,y]) => f(360+x*234)+','+f(232-y*234);
export function makePlate(s,steps,rays,{prefix='plate',inspect=false,includeRecipe=true}={}) {
  const {vertices,title,label}=geometries[s.geometry];
  const p=palettes[s.ink], polys=[],lines=[],terminals=[];
  const visible=rays.map(r=>[r.start,...r.events.slice(0,steps).map(e=>e.point)]);
  for(let i=0;i<rays.length;i++){
    const pts=visible[i], color=i<3?p.hot:p.wire;
    if(pts.length>1) lines.push('<polyline points="'+pts.map(coord).join(' ')+'" stroke="'+color+'" stroke-width="'+(i===4?1.15:.65)+'" opacity=".91"/>');
    if(i===0 || i===4){
      const other=visible[i+2], n=Math.min(pts.length,other.length);
      for(let k=1;k<n;k++){
        if(rays[i].events[k-1].edge!==rays[i+2].events[k-1].edge) continue;
        polys.push('<polygon points="'+[pts[k-1],pts[k],other[k],other[k-1]].map(coord).join(' ')+'" fill="'+color+'" opacity=".10"/>');
      }
    }
    const event=rays[i].events[Math.min(steps,rays[i].events.length)-1];
    if(event && event.kind!=='reflection'){
      const [x,y]=coord(event.point).split(',');
      terminals.push('<circle cx="'+x+'" cy="'+y+'" r="3.5" fill="none" stroke="'+p.hot+'" stroke-width="1.5"/>');
    }
  }
  const register=rays[4].events.slice(0,steps).map((e,i)=>{
    const y=83+i*(279/Math.max(steps,24)), x=639;
    return '<path d="M'+x+' '+f(y)+'h'+((e.edge??0)*2.6+4)+'"/>';
  }).join('');
  const marks=[[36,34],[684,34],[36,430],[684,430]].map(([x,y])=>'<path d="M'+(x-4)+' '+y+'h8m-4 -4v8"/>').join('');
  const inspected=inspect?inspectContact(rays[4],steps):null;
  let overlay='';
  if(inspected && inspected.kind!=='empty'){
    const [x,y]=coord(inspected.point).split(',');
    overlay='<g fill="none" stroke="#fff" stroke-width="2.1"><path d="M'+coord(inspected.start)+' L'+coord(inspected.point)+'"/><circle cx="'+x+'" cy="'+y+'" r="5.5" fill="'+p.field+'"/></g>';
  }
  const metadata=includeRecipe?'<metadata id="mirror-folio-recipe">'+JSON.stringify(recipe(s,steps))+'</metadata>':'';
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 492" width="720" height="492" role="img" aria-labelledby="'+prefix+'-title '+prefix+'-desc"><title id="'+prefix+'-title">'+title+' · '+label+' reflection print</title><desc id="'+prefix+'-desc">Nine adjacent rays traced for '+steps+' of '+s.depth+' boundary contacts each. Colors mark two groups of rays. The right register records the central ray’s struck edges.</desc>'+metadata+
    '<rect width="720" height="492" fill="#f6f0db"/><rect x="25" y="23" width="670" height="418" fill="'+p.field+'"/>'+
    '<g fill="none" stroke="'+p.register+'" stroke-width=".7" opacity=".8">'+marks+'</g>'+
    '<g fill="'+p.register+'" font-family="monospace" font-size="8" letter-spacing="1.3"><text transform="translate(56 378) rotate(-90)">MIRROR FOLIO / SEED '+s.seed+'</text><text transform="translate(648 65) rotate(90)" font-size="7">E</text></g>'+
    '<polygon points="'+vertices.map(coord).join(' ')+'" stroke="'+p.wire+'" opacity=".54" fill="none" stroke-width=".85"/>'+
    '<g opacity="'+(inspect ? .20 : 1)+'">'+polys.join('')+'<g fill="none" stroke-linejoin="round">'+lines.join('')+'</g>'+terminals.join('')+'</g>'+overlay+
    '<g fill="none" stroke="'+p.register+'" stroke-width=".9" opacity=".82">'+register+'</g>'+
    '<text x="26" y="471" font-family="Georgia,serif" font-size="21" font-style="italic" fill="#333731">'+title+'</text>'+
    '<text x="695" y="469" text-anchor="end" font-family="monospace" font-size="9" letter-spacing=".8" fill="#414439">'+label.toUpperCase()+'  /  '+s.angle+'°  /  '+steps+' CONTACTS</text></svg>';
}

export function pairRecipe(held,working) {
  return {format:'mirror-folio-pair',version:1,held,working};
}
export function readEdition(value) {
  if(value?.format!=='mirror-folio-pair') return {held:null,working:readRecipe(value)};
  if(value.version!==1) throw new Error('Choose a supported Mirror Folio pair.');
  return {held:readRecipe(value.held),working:readRecipe(value.working)};
}
export function makePair(held,working) {
  const leaves=[held,working].map((r,i)=>{
    const x=16+i*740, label=i?'B':'A', s=r.settings;
    const art=makePlate(s,r.steps,cast(s),{prefix:'leaf-'+label,includeRecipe:false});
    return '<g transform="translate('+x+' 48)">'+art+'</g><text x="'+x+'" y="32">'+label+' / '+s.angle+'° / Seed '+s.seed+' / Contact '+r.steps+'</text>';
  });
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1492 556" width="1492" height="556" role="img" aria-labelledby="pair-title"><title id="pair-title">Mirror Folio · paired impressions</title><metadata id="mirror-folio-recipe">'+JSON.stringify(pairRecipe(held,working))+'</metadata><rect width="1492" height="556" fill="#d7d8ca"/><g font-family="monospace" font-size="14" fill="#262d2d">'+leaves.join('')+'</g></svg>';
}
