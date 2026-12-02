import {travel, flip} from './engine.mjs';
export const palettes = {
  'Mulberry / ember':['#402d71','#d64e2b','#f3e4c9'],
  'Pine / ochre':['#164e49','#a85b13','#eee7c9'],
  'Cobalt / rose':['#223d85','#b83961','#eee6d9']
};
export const studies = [
  {name:'Echo lattice',rule:126,marks:[1/6,1/2,5/6],spread:1},
  {name:'Oblique drift',rule:60,marks:[0.13,0.38,0.64,0.87],spread:2},
  {name:'Night relay',rule:150,marks:[0.22,0.5,0.78],spread:3}
];
export const LIMIT=1024, MAX_PLATES=12;
export function createPlate(study=0,width=79) {
  const {name,rule,marks,spread}=studies[study];
  const sites=marks.map(m=>Math.round((width-1)*m));
  const row=offsets=>Array.from({length:width},(_,x)=>Number(sites.some(s=>offsets.some(o=>(s+o+width)%width===x)))).join('');
  return {name,anchor:0,pair:[row([0]),row([-spread,spread])],rule,reference:null,source:null};
}
export function newAtlas(){
  return {format:'reverse-rule-atlas',version:1,plates:[createPlate()],active:0,time:0,cell:39,probe:0,radius:24,palette:Object.keys(palettes)[0],view:'plate'};
}
export function checkpoint(plate, time) {
  return {anchor:time,rule:plate.rule,pair:travel(plate.pair,plate.rule,time-plate.anchor)};
}
export function endpointSubject(atlas) {
  const plate=atlas.plates[atlas.active];
  return atlas.view==='source' ? plate.reference : plate;
}
export function portablePair(subject,time) {
  return {format:'reverse-rule-pair',version:1,...checkpoint(subject,time)};
}
export function createFork(atlas) {
  if(atlas.plates.length>=MAX_PLATES) throw Error('The atlas holds 12 plates. Save this atlas and start another.');
  const old=atlas.plates[atlas.active];
  const reference=checkpoint(endpointSubject(atlas),atlas.probe);
  const sourcePlate=atlas.view==='source' ? old.source.plate : atlas.active;
  const fork={...reference,name:'Fork '+String(atlas.plates.length).padStart(2,'0'),pair:[reference.pair[0],flip(reference.pair[1],atlas.cell)],reference,
    source:{plate:sourcePlate,cell:atlas.cell,time:atlas.probe}};
  atlas.plates.push(fork);
  atlas.active=atlas.plates.length-1;
  atlas.time=atlas.probe;
  atlas.view='difference';
}
const int=(v,a,b)=>Number.isInteger(v)&&v>=a&&v<=b;
function validPair(o) {
  return o && int(o.rule,0,255)&&int(o.anchor,-LIMIT,LIMIT)&&Array.isArray(o.pair)&&o.pair.length===2&&
    o.pair.every(s=>typeof s==='string'&&/^[01]+$/.test(s)&&int(s.length,1,127)) && o.pair[0].length===o.pair[1].length;
}
export function readAtlas(input) {
  if (!input || input.version!==1) throw Error('Unsupported atlas version.');
  if(input.format==='reverse-rule-pair'){
    if(!validPair(input))throw Error('Invalid state pair.');
    const a=newAtlas();
    a.plates=[{name:'Recovered pair',anchor:input.anchor,rule:input.rule,pair:[...input.pair],source:null,reference:null}];
    a.time=a.probe=input.anchor; a.cell=Math.floor(input.pair[0].length/2);
    return a;
  }
  if(input.format!=='reverse-rule-atlas'||!Array.isArray(input.plates)||!int(input.plates.length,1,MAX_PLATES))throw Error('Invalid plate collection.');
  for (const [index,p] of input.plates.entries()){
    if(!validPair(p)||typeof p.name!=='string'||p.name.length<1||p.name.length>60) throw Error('Invalid plate or seed.');
    if(p.reference!==null || p.source!==null) {
      if(!validPair(p.reference)||p.reference.pair[0].length!==p.pair[0].length||!p.source||
        !int(p.source.plate,0,index-1)||!int(p.source.cell,0,p.pair[0].length-1)||p.source.time!==p.anchor||
        p.reference.anchor!==p.anchor || input.plates[p.source.plate].pair[0].length!==p.pair[0].length)throw Error('Invalid fork reference.');
    }
  }
  if(!int(input.active,0,input.plates.length-1)||!int(input.time,-LIMIT,LIMIT)||!int(input.probe,-LIMIT,LIMIT)||
     !int(input.cell,0,input.plates[input.active].pair[0].length-1)||![12,24,36].includes(input.radius)||
     !Object.hasOwn(palettes,input.palette)||!['plate','source','difference'].includes(input.view)||
     (!input.plates[input.active].reference&&input.view!=='plate'))throw Error('Invalid atlas controls.');
  return input;
}
