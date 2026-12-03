'use strict';
const fs=require('node:fs'),path=require('node:path'),Alley=require('../core');
const street=Alley.sample;
for(const [name,body] of Object.entries({'mercer-lane.fold.json':JSON.stringify(street,null,2)+'\n','mercer-lane.svg':Alley.svg(street),'mercer-lane.pdf':Alley.pdf(street)}))fs.writeFileSync(path.join(__dirname,name),body);
