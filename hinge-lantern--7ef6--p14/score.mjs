import {solids,validTree} from './geometry.mjs';
export function checkPose(p) {
  if(!p||!Object.hasOwn(solids,p.solid)||!validTree(solids[p.solid],p.tree))throw Error('Choose a supported solid and a connected set of five hinges.');
  for(const [key,min,max] of [['opening',0,100],['yaw',-180,180],['pitch',-89,90]]){
    if(!Number.isFinite(p[key])||p[key]<min||p[key]>max)throw Error('Pose outside the supported opening or camera range.');
  }
  return {solid:p.solid,tree:[...p.tree],opening:p.opening,yaw:p.yaw,pitch:p.pitch};
}
export function parseScore(raw){
  if(typeof raw!=='string'||raw.length>65536)throw Error('Score exceeds 64 KiB.');
  let x;try{x=JSON.parse(raw);}catch{throw Error('This file is not valid JSON.');}
  if(x?.format!=='hinge-lantern/1'||!Array.isArray(x.cues)||x.cues.length>16)throw Error('Expected a Hinge Lantern score with up to 16 poses.');
  return {format:x.format,current:checkPose(x.current),cues:x.cues.map(checkPose)};
}
export const serialize=(current,cues)=>JSON.stringify({format:'hinge-lantern/1',current:checkPose(current),cues:cues.map(checkPose)},null,2);
