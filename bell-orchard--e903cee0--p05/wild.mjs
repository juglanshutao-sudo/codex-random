import { BELLS, EMPTY, issue, renderScore } from "./engine.mjs";

export function validSeed(value) {
  return Number.isInteger(value) && value>=1 && value<=999999;
}
export function seedCode(seed) {return String(seed).padStart(6,"0");}

// Version one keeps its PRNG and ordering stable so a printed seed reproduces
// the same score. Every accepted pattern contains three timbres and a unison.
export function wildGrove(seed) {
  if(!validSeed(seed)) throw RangeError("Use a seed from 1 to 999999.");
  let state=seed;
  function random() {
    state=(state+0x6d2b79f5)>>>0;
    let bits=Math.imul(state^(state>>>15),state|1);
    bits^=bits+Math.imul(bits^(bits>>>7),bits|61);
    return ((bits^(bits>>>14))>>>0)/4294967296;
  }
  const n=7+Math.floor(random()*4), rings=Math.floor(n*.65);
  const slots=Array(n).fill(EMPTY);
  function build(t,used) {
    if(t===n) {
      if(used!==rings || !BELLS.every((_,i)=>slots.includes(i)))return false;
      return renderScore(slots).some(row=>row.some(count=>count>1));
    }
    if(used+n-t<rings) return false;
    const order=[EMPTY,0,1,2];
    for(let i=order.length-1;i>0;i--) {
      const j=Math.floor(random()*(i+1));
      [order[i],order[j]]=[order[j],order[i]];
    }
    for(const id of order) {
      if(id!==EMPTY && (used===rings || issue(slots,t,id)))continue;
      slots[t]=id;
      if(build(t+1,used+(id!==EMPTY?1:0)))return true;
      slots[t]=EMPTY;
    }
    return false;
  }
  if(!build(0,0)) throw Error("No legal grove for this format.");
  return {name:"Wild grove",n,rings,target:renderScore(slots),seed};
}
