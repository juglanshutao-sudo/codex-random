import {readFileSync} from 'node:fs';
import {makeWitness,verifyWitness} from './src/recovery.mjs';

const paths=process.argv.slice(2);
try{
  if(paths.length<1||paths.length>2) throw Error('Usage: node verify.mjs WITNESS.json | ENDPOINT.json TARGET.json');
  const files=paths.map(path=>JSON.parse(readFileSync(path,'utf8')));
  const report=paths.length===2 ? makeWitness(...files) : files[0];
  const result=verifyWitness(report);
  console.log(JSON.stringify(paths.length===2?report:result,null,2));
  process.exitCode=result.matched?0:1;
}catch(error){
  console.error(error.message);
  process.exitCode=2;
}
