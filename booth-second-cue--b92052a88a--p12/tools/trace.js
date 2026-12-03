#!/usr/bin/env node
/* Read the same action format as the booth and return the actual projected stream. */
'use strict';
const fs=require('node:fs'), E=require('../engine.js');
require('../assets/dialogue.js');
try{
  if(process.argv.length!==3)throw Error('Usage: node tools/trace.js examples/ferry-perfect.json');
  const record=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
  const s=E.replay(record);
  console.log(JSON.stringify({film:s.film.id,joins:s.joins,diagnostics:E.diagnose(s,SpeechMap[s.film.id]),summary:E.summary(s,SpeechMap[s.film.id]),rows:s.rows}));
}catch(e){console.error(e.message);process.exitCode=2;}
