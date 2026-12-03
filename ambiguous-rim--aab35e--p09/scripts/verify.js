'use strict';
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const Rim=require('../geometry.js');
const Art=require('../art.js')(Rim);
const Paper=require('./paper.js')(Rim);
const verify=require('./checks.js');
const expected=require('./generate.js');
const stored={};
for(const [name,content] of Object.entries(expected)){
  stored[name]=fs.readFileSync(path.join(__dirname,'..',name),'utf8');
  assert.equal(stored[name],content,'Generated asset drift: '+name);
}
const metrics=verify(Rim,Art,Paper,stored);
console.log(JSON.stringify(metrics,null,2));
const eventSmoke=require('./event-smoke.js');
console.log(eventSmoke(fs.readFileSync(path.join(__dirname,'..','app.js'),'utf8'),Rim,require('../art.js')).join('\n'));

const stock=require('./check-assembly.js');
for(const scene of Rim.scenes)console.log(JSON.stringify(stock(scene.id,stored,false)));
