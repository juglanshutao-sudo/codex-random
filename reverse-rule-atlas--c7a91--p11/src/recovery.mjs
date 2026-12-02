import {readAtlas, portablePair} from './model.mjs';

export function readEndpoint(input) {
  if(input?.format!=='reverse-rule-pair') throw Error('Choose a saved state pair.');
  const p=readAtlas(input).plates[0];
  return portablePair(p,p.anchor);
}
export function makeWitness(endFile,targetFile) {
  const endpoint=readEndpoint(endFile), target=readEndpoint(targetFile);
  if(endpoint.rule!==target.rule) throw Error('Rules differ: '+endpoint.rule+' and '+target.rule+'.');
  if(endpoint.pair[0].length!==target.pair[0].length) throw Error('The two rings have different widths.');
  const reconstructed=portablePair(endpoint,target.anchor).pair;
  const mismatches=reconstructed.map((row,i)=>{
    const positions=[];
    for(let x=0;x<row.length;x++) if(row[x]!==target.pair[i][x]) positions.push(x);
    return positions;
  });
  const result={steps:target.anchor-endpoint.anchor,reconstructed,mismatches,matched:mismatches.every(cells=>cells.length===0)};
  return {format:'reverse-rule-witness',version:1,endpoint,target,result};
}
export function verifyWitness(input) {
  if(input?.format!=='reverse-rule-witness'||input.version!==1||!input.result) throw Error('Unsupported recovery witness.');
  const actual=makeWitness(input.endpoint,input.target).result;
  for(const key of Object.keys(actual)) {
    if(JSON.stringify(actual[key])!==JSON.stringify(input.result[key])) throw Error('Recorded '+key+' differs from the replay.');
  }
  return actual;
}
