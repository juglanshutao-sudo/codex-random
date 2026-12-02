import {writeFileSync} from 'node:fs';
import {openChart} from '../src/charts.js';
import {nearest,trace,tileName,portName} from '../src/engine.js';
const chart = openChart(0), frames=[];
let mask = chart.start, flipped=null;
while(true) {
  const state=trace(chart.b,mask);
  const linked=chart.pairs.filter(([a,b])=>state.pairs.some(([c,d])=>a===c&&b===d)).length;
  frames.push({flipped,mask,connections:state.pairs.map(pair=>pair.map(portName).join('–')),closedLoops:state.loops.length,matched:linked});
  const next=nearest(mask,chart.answers);
  if(next.tile===null) break;
  flipped=tileName(next.tile,chart.n);mask^=1<<next.tile;
}
const data={name:chart.name,chart:1,seed:0,expectedPairs:chart.pairs.map(pair=>pair.map(portName).join('–')),expectedClosedLoops:chart.rings,frames};
writeFileSync('evidence/demo.json',JSON.stringify(data,null,2)+'\n');
console.log(JSON.stringify(data));
