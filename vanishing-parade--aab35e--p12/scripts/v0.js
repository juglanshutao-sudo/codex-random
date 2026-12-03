/* Minimal ring experiment, before illustration. Every nonempty site must carry a complete
   ordered figure after adjacent duplicate layers are identified as a folded layer. */
function run(sequence){
  const n=sequence.length+1;
  const words=Array.from({length:n},(_,phase)=>
    Array.from({length:n},(_,j)=>sequence.slice(0,(j+phase)%n)+sequence.slice(j)));
  const outcomes=words.map((ws,phase)=>({
    phase,occupants:ws.filter(Boolean).length,
    anatomicallyOrdered:ws.every(s=>!s||s.replace(/(.)\1+/g,"$1")===sequence),words:ws
  }));
  if(outcomes.filter(s=>s.anatomicallyOrdered).map(s=>s.phase).join()!= "0,1")throw Error("phase constraint");
  if(outcomes[0].occupants-outcomes[1].occupants!==1)throw Error("target count");
  return outcomes;
}
const evidence={quay:run("CHBKS"),lantern:run("CHBPKS")};
if(typeof module==="object" && require.main===module){
  require("node:assert/strict").deepEqual(evidence,require("../evidence/v0-enumeration.json"));
  console.log(JSON.stringify(evidence,null,2));
}
