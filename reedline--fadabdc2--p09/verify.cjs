"use strict";
const assert = require("node:assert/strict"), e = require("./engine.js");
const board = e.position(["c3"],["e3","f3","g3","i3"]);
function find(b, from, to, mode, chain=null) {
  return e.moves(b,1,chain).find(m=>m.from===e.pos(from)&&m.to===e.pos(to)&&m.mode===mode);
}
const take=find(board,"c3","d3","A");
assert.deepEqual(take.taken.map(e.name),["e3","f3","g3"]);
const after=e.advance(board,take);assert.equal(after[e.pos("i3")],-1);assert.equal(board[e.pos("c3")],1);
assert(e.moves(board,1).every(m=>m.mode!=="P"));
const withdrawal=e.position(["f4","h4"],["g4","i4"]);
assert.deepEqual(find(withdrawal,"f4","e4","W").taken.map(e.name),["g4"]);
assert.equal(e.links[e.pos("e2")].length,4);assert.equal(e.links[e.pos("e3")].length,8);
const open=e.opening();assert.equal(open.filter(n=>n===1).length,22);assert.equal(open.filter(n=>n===-1).length,22);assert.equal(open[e.pos("e3")],0);
assert.deepEqual(open.slice(18,27),[-1,1,-1,1,0,-1,1,-1,1]);
assert(e.moves(open,1).every(m=>m.to===e.pos("e3")));
assert.equal(e.moves(e.position(["a1"],["i5"]),1).length,3);
const b=e.position(["d3"],["c3","g3","f3"]);
const first=find(b,"d3","e3","W"), c=e.follow(null,first), next=e.advance(b,first);
assert(find(next,"e3","f3","A")===undefined); // occupied destination
const repeat=e.position(["e3"],["g3","c3","d1"]);
assert(find(repeat,"e3","f3","A"));assert(!find(repeat,"e3","f3","A",c));
assert(find(repeat,"e3","d3","A"));assert(!find(repeat,"e3","d3","A",c));
const study=require("./positions.js")[0],start=e.position(study.light,study.dark);
const prefixes=e.turns(start,1).map(t=>t.steps.map(e.notation).join("/"));
assert(prefixes.includes("d3–e3A"));assert(prefixes.includes("d3–e3A/e3–d4W"));
assert.equal(e.choose(start,1).board.includes(-1),false);
console.log("Printed capture diagrams, strong/weak grid, opening, compulsory capture, quiet turn, history restrictions, voluntary stopping and AI immediate win passed.");
const counterplay=e.position(["e5","g4","d3","b2","e1","h1"],["c5","f5","i5","e4","b3","c3"]);
const count=t=>t.steps.reduce((n,m)=>n+m.taken.length,0);
const greedy=e.turns(counterplay,-1).sort((a,b)=>count(b)-count(a))[0];
const counter=e.choose(counterplay,-1);
const maxReply=t=>Math.max(0,...e.turns(t.board,1).map(count));
assert.deepEqual([count(greedy),maxReply(greedy)],[3,3]);
assert.deepEqual([count(counter),maxReply(counter)],[2,1]);
console.log("Counterplay fixture: greedy captures 3 and concedes 3; Basalt captures 2 and concedes at most 1.");
