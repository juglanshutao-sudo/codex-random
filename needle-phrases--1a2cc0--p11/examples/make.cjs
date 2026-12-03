const fs=require('node:fs'),path=require('node:path');
const D=require('../dsp.js'),N=require('../score.js');
const target=path.resolve(process.argv[2]||__dirname);
fs.mkdirSync(target,{recursive:true});
const original=D.source();
fs.writeFileSync(path.join(target,'wax-syllable.wav'),D.wav(original));
for(const score of D.presets){
  const stem=score.name.toLowerCase().replaceAll(' ','-'),pcm=D.render(score,original);
  fs.writeFileSync(path.join(target,stem+'.json'),JSON.stringify(score,null,2)+'\n');
  fs.writeFileSync(path.join(target,stem+'.wav'),D.wav(pcm));
  fs.writeFileSync(path.join(target,stem+'.svg'),N.drawing(score,800,-1,true));
  fs.writeFileSync(path.join(target,stem+'.csv'),N.beatTable(score,pcm,D.rate));
}
