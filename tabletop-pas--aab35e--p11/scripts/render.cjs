'use strict';
const fs=require('node:fs'), path=require('node:path');
const S=require('../score.js'), sound=require('../sound.js');
const {paperScore,paperMat,practiceCard}=require('./paper.cjs');
const root=path.resolve(__dirname,'..');
const parts=path.join(root,'parts');
fs.mkdirSync(parts,{recursive:true});
for(const [name,hand] of [['duet','both'],['hand-a','L'],['hand-b','R']]) {
  fs.writeFileSync(path.join(parts,name+'.html'),paperScore(S,hand));
}
fs.writeFileSync(path.join(parts,'mat.html'),paperMat(S));
fs.writeFileSync(path.join(parts,'practice.html'),practiceCard(S));
fs.writeFileSync(path.join(parts,'mat.svg'),S.matSVG());
if(process.argv[2]==='--audio') {
  const folder=path.resolve(process.argv[3]||path.join(root,'audio'));
  fs.mkdirSync(folder,{recursive:true});
  for(const v of Object.keys(S.tempos)){
    fs.writeFileSync(path.join(folder,'handover-'+S.tempos[v]+'bpm.wav'),Buffer.from(sound.wav(S,v)));
  }
}
