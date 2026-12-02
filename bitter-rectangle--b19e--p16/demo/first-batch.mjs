// Reproduce an optimal first match, including the finite proof of its opening.
import {analyze,bite,coord,levels,size,strategy} from '../engine.mjs';
let rows=levels[0].rows,step=0;
const proof=strategy(rows);
console.log('Opening proof contains',Object.keys(proof.nodes).length,'positions.');
while(size(rows)>1){
  const {move}=analyze(rows);
  rows=bite(rows,move);
  console.log(++step,step%2?'You':'Chocolatier',coord(move),'→',rows.join('/'));
}
console.log('Only poison remains for the chocolatier.');
