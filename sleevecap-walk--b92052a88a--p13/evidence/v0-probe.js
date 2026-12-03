'use strict';
// Construct two 90-degree arcs and two right triangles. Each has an exact length.
const hypot = (a,b) => Math.hypot(a,b);
const arm = [hypot(30,40), hypot(30,40)];
const cap = [58,42];
const arc = 20 * Math.PI/2;
const local = cap.map((x,i)=>x-arm[i]);
if (local.join() !== '8,-8') throw Error('cancellation oracle');
console.log(JSON.stringify({units:'mm',arm,cap,local,total:local[0]+local[1],quarterCircleR20:arc},null,2));
