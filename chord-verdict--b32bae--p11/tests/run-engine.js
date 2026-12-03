const fs=require('node:fs');
const {simulate}=require('../engine.js');
const sessions=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(sessions.map(s=>simulate(s,false).output)));
