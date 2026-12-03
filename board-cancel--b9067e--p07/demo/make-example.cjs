// Constructed tournament desk example, values denote final positions.
const {fresh,replay} = require("../scoring.js");
const fs=require("node:fs");
const side = code => [...code].map(c=>({h:"hole",b:"board",z:"zero"}[c]));
const pair = (a,b) => ({A:side(a),B:side(b)});
const game = fresh("B");
game.rounds = [
  pair("hhbz","bbbb"), pair("bbbb","bbbb"), pair("zzzz","hhzz"),
  pair("hhzz","zzzz"), pair("hhbz","bbbb"),
];
const state={game,names:["橙队","蓝队"],draft:pair("hhb","hbb"),edit:null};
fs.writeFileSync(__dirname+"/match.json",JSON.stringify(state,null,2)+"\n");
fs.writeFileSync(__dirname+"/replay.json",JSON.stringify(replay(game),null,2)+"\n");
