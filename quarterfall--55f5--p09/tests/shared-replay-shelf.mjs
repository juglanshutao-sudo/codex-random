import {readFileSync} from 'node:fs';
import * as engine from '../engine.mjs';
function run(source, engine){
const {advance,decode,encode,initial,legal,replay}=engine;
const init=source.split('const isHuman=')[0].split('\n').slice(2).join('\n');
const save=source.slice(source.indexOf('function save(){'),source.indexOf('async function play('));
const open=source.slice(source.indexOf("$('shelf').onclick"),source.indexOf("$('study').onclick"));
const A='QF1-51516353',B='QF1-5353435',sk='quarterfall.shelf.v1',mk='quarterfall.match.v1';
const expect=(actual,want,msg)=>{if(JSON.stringify(actual)!==JSON.stringify(want))throw Error(msg+': '+JSON.stringify(actual)+' != '+JSON.stringify(want));};
const codes=disk=>JSON.parse(disk.get(sk)??'[]').map(x=>encode(x.moves));
function tab(disk,deny=false){
  const els=new Map(),get=id=>{if(!els.has(id))els.set(id,{children:[],append(x){this.children.push(x);}});return els.get(id);};
  const api=[replay,decode,encode,()=>({matches:true}),value=>JSON.parse(JSON.stringify(value)),{getItem:k=>{if(deny)throw Error('denied');return disk.get(k)??null;},setItem:(k,v)=>{if(deny)throw Error('denied');disk.set(k,v);}}, {getElementById:get,createElement:()=>({})},s=>String(s.count),(_title,html)=>{get('savedGames').children=[];get('heading').html=html;}];
  return Function('replay','decode','encode','matchMedia','structuredClone','localStorage','document','resultText','modal',init+'\n'+save+'\n'+open+`
return {
finish(code){match=newGame(decode(code),'club',1,'local');live=replay(match.moves);if(!live.outcome)throw Error('not terminal');save();},
shelf(){ $('shelf').onclick();return {count:$('savedGames').children.length,html:$('heading').html};}
};`)(...api);
}
for(const [first,last] of [[A,B],[B,A]]){
  const disk=new Map(),a=tab(disk),b=tab(disk);
  a.finish(first);const live=disk.get(mk);
  expect(b.shelf().count,1,'pre-opened tab sees shared shelf');
  expect(disk.get(mk),live,'opening shelf does not modify live save');
  b.finish(last);expect(codes(disk),[last,first],'second terminal write preserves first');
  expect(tab(disk).shelf().count,2,'fresh tab sees both');
}
const disk=new Map(),tabs=[tab(disk),tab(disk)],cases=new Set([A,B]);let seed=5115;
for(let attempt=0;cases.size<15 && attempt<160;attempt++){
  let s=initial(),moves=[];
  while(!s.outcome){const lanes=legal(s);seed=(Math.imul(seed,1664525)+1013904223)>>>0;const lane=lanes[(seed>>>8)%lanes.length];moves.push(lane);s=advance(s,lane);}
  cases.add(encode(moves));
}
expect(cases.size,15,'checked fifteen distinct games');
const all=[...cases],twelve=all.slice(-12).reverse(),repeat=twelve[5];
all.forEach((x,i)=>tabs[i%2].finish(x));
expect(codes(disk),twelve,'ordered twelve game limit');
tabs[0].finish(repeat);
expect(codes(disk),[repeat,...twelve.filter(x=>x!==repeat)],'duplicate promoted without clone');
disk.set(sk,JSON.stringify([{moves:'bad'},...JSON.parse(disk.get(sk))]));
expect(tabs[1].shelf().count,12,'bad entry filtered');
disk.set(sk,'[]');expect(tabs[1].shelf().count,0,'valid reset read live');
tabs[1].finish(B);expect(codes(disk),[B],'valid reset not resurrected');
const denied=tab(new Map(),true);denied.finish(A);
expect(denied.shelf().count,1,'storage denied keeps local replay');
expect(denied.shelf().html.includes('Browser storage is unavailable'),true,'storage denial visible');
return 'shared shelf passed, both orders, cap, dedupe, corrupt entry, clear, and denied storage';
}
const app=readFileSync(process.argv[2] ?? new URL('../app.mjs',import.meta.url),'utf8');
console.log(run(app,engine));
