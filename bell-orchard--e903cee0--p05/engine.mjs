export const BELLS = [
  {name:"Alder", symbol:"A", direct:0, echo:2, delay:2, gap:3, paint:"#d68758", light:"#f4c08c", dark:"#7c432f"},
  {name:"Birch", symbol:"B", direct:1, echo:0, delay:1, gap:2, paint:"#e0b256", light:"#f5d68a", dark:"#8e682e"},
  {name:"Cedar", symbol:"C", direct:0, echo:1, delay:2, gap:2, paint:"#8bb6a0", light:"#c7dfbc", dark:"#4a7869"}
];
export const PITCHES = ["C","E","G"];
export const EMPTY = -1;
const definitions = [
  ["First light", "Two bells answer each other at the edge of the orchard.", 6, [[0,0],[3,1]]],
  ["The returning note", "A single pitch can belong to a strike or to an echo.", 6, [[0,2],[1,1],[3,2]]],
  ["Double blossom", "Two notes in one cell must sound together.", 7, [[0,1],[1,0],[3,2],[4,1]]],
  ["Copper weather", "Listen for the longer pause between Alder strikes.", 8, [[0,0],[1,2],[3,0],[4,1],[5,2]]],
  ["The braided bough", "Overlapping tails hide the order of the strikes.", 9, [[0,2],[1,0],[2,1],[4,0],[5,2],[7,1]]],
  ["Evening chorus", "Weave all three voices into the closing phrase.", 10, [[0,1],[1,2],[2,0],[3,1],[5,0],[6,2],[8,1]]]
];
export function emptyScore(n) { return PITCHES.map(()=>Array(n).fill(0)); }
export function renderScore(slots) {
  const score=emptyScore(slots.length);
  slots.forEach((id,time)=>{
    if(id===EMPTY) return;
    const bell=BELLS[id];
    score[bell.direct][time]++;
    score[bell.echo][time+bell.delay]++;
  });
  return score;
}
export function issue(slots, time, id) {
  if(id===EMPTY) return "";
  const bell=BELLS[id];
  if(time+bell.delay>=slots.length) return bell.name+"’s echo would fall after the last beat.";
  if(slots.some((other,t)=>other===id && t!==time && Math.abs(t-time)<bell.gap)) {
    return bell.name+" needs "+bell.gap+" beats between strikes.";
  }
  return "";
}
export function valid(slots,n) {
  return Array.isArray(slots) && slots.length===n && slots.every((id,t)=>
    Number.isInteger(id) && id>=EMPTY && id<BELLS.length && !issue(slots,t,id));
}
export function equalScore(a,b) {
  return a.every((row,p)=>row.every((n,t)=>n===b[p][t]));
}
export const GROVES = definitions.map(([name,story,n,entries])=>{
  const pattern=Array(n).fill(EMPTY);
  for(const [time,id] of entries) pattern[time]=id;
  if(!valid(pattern,n)) throw Error("Invalid campaign pattern");
  return {name,story,n,target:renderScore(pattern),rings:entries.length};
});

// At time t every earlier echo has already been counted. Once the direct note
// at t is chosen, no future strike can change this column, so it is final.
export function solutions(target, fixed=[]) {
  const n=target[0].length;
  const slots=Array(n).fill(EMPTY);
  const score=emptyScore(n);
  const found=[];
  function search(t) {
    if(t===n) { found.push([...slots]); return; }
    for(const id of [EMPTY,0,1,2]) {
      if(fixed[t]!=null && fixed[t]!==id) continue;
      if(issue(slots,t,id)) continue;
      const b=BELLS[id];
      if(b && score[b.echo][t+b.delay]>=target[b.echo][t+b.delay]) continue;
      slots[t]=id;
      if(b) { score[b.direct][t]++; score[b.echo][t+b.delay]++; }
      if(score.every((r,p)=>r[t]===target[p][t])) search(t+1);
      if(b) { score[b.direct][t]--; score[b.echo][t+b.delay]--; }
      slots[t]=EMPTY;
    }
  }
  search(0);
  return found;
}
export function hint(target,slots) {
  const locks=slots.map(id=>id===EMPTY ? null : id);
  let choices=solutions(target,locks);
  if(!choices.length) {
    choices=solutions(target);
    const edits=solution=>solution.filter((id,t)=>id!==slots[t]).length;
    choices.sort((a,b)=>edits(a)-edits(b));
    if(!choices.length) return null;
    const t=slots.findIndex((id,t)=>id!==EMPTY && id!==choices[0][t]);
    return {t,id:EMPTY};
  }
  const t=choices[0].findIndex((id,t)=>id!==slots[t]);
  return t===-1 ? null : {t,id:choices[0][t]};
}
