import {readFileSync,statSync} from 'node:fs';
import {verifyCert} from './src/engine.mjs';
import {levels} from './src/levels.mjs';
try{
  const file=process.argv[2];
  if(!file) throw Error('Usage: node verify.mjs <certificate.json>');
  const info=statSync(file);
  if(!info.isFile()||info.size>100000) throw Error('Expected a JSON file of at most 100 KB.');
  const doc=JSON.parse(readFileSync(file,'utf8'));
  const {level,path,states}=verifyCert(levels,doc);
  console.log(JSON.stringify({verified:true,level:level.id,moves:path.length,final:states.at(-1)}));
}catch(e){console.error('Rejected: '+e.message);process.exitCode=1;}
