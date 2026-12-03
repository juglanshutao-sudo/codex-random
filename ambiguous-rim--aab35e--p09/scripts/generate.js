'use strict';
const fs = require('node:fs');
const path = require('node:path');
const Rim = require('../geometry.js');
const Art = require('../art.js')(Rim);
const Paper = require('./paper.js')(Rim);
const evidenceArt = require('./evidence-art.js');
const meshObj = require('./mesh-obj.js');
const root = path.resolve(__dirname,'..');
const items = evidenceArt(Rim, Art);
for (const scene of Rim.scenes) {
  const sheet = Paper.sheet(scene);
  items['patterns/'+scene.id+'.svg'] = Paper.svg(sheet);
  items['patterns/'+scene.id+'.pdf'] = Paper.pdf(sheet);
  items['meshes/'+scene.id+'.obj'] = meshObj(Rim,scene);
}
if (require.main === module) {
  for(const [name,content] of Object.entries(items)){
    const target = path.join(root,name);
    fs.mkdirSync(path.dirname(target), {recursive:true});
    fs.writeFileSync(target,content);
  }
  console.log('Generated '+Object.keys(items).length+' artwork, mesh and paper files.');
}
module.exports = items;
