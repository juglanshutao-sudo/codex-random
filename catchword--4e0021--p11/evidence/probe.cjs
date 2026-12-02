const e = require('../engine.js');
const facts = [
  {kind:"signature",leaf:3,position:2},
  {kind:"catchword",leaf:0,opens:[3]},
  {kind:"text",leaf:4,later:5}
];
for (const i of [-1,0,1,2]) {
  const orders=e.candidates(3,facts.filter((_,j)=>j!==i));
  console.log(i===-1?"All observations":"Omit observation "+(i+1),orders.length,JSON.stringify(orders.slice(0,2)));
}
