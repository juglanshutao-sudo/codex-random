// Deterministic level design search. The catalog keeps only the selected puzzles.
const E=require("../engine.js");
let seed=74319;
function integer(a,b){ seed=(Math.imul(seed,1664525)+1013904223)>>>0; return a+Math.floor(seed/4294967296*(b-a+1)); }
function enumerate(l,s,path,ends) {
  if(s.status!=="playing"){ends[s.status].push(path);return}
  for(let a=0;a<=(s.left ? 2:0);a++) enumerate(l,E.step(l,s,a),path+a,ends);
}
const selected=[];
for(let k=0;k<150000 && selected.length<6;k++){
  const n=[4,5,6,6,7,8][selected.length];
  const l={t:[0,0,0].map(()=>integer(7,22)),safe:[0,0,0].map(()=>integer(2,4)),cap:[0,0,0].map(()=>integer(1,5)),budget:[2,2,3,3,3,4][selected.length],wind:Array.from({length:n},()=>[integer(0,2),integer(2,5)]),target:integer(3,8)};
  const ends={won:[],cracked:[],hot:[]};
  enumerate(l,E.initial(l),"",ends);
  if(!ends.hot.length||!ends.cracked.length||!ends.won.length||ends.won.length>8)continue;
  if(ends.won.some(p=>!p.includes("1")||!p.includes("2")))continue;
  if(k && selected.length && ends.won.every(p=>p[0]===selected.at(-1).example[0]))continue;
  selected.push({level:l,example:ends.won[0],wins:ends.won.length});
}
console.log(JSON.stringify(selected,null,2));
