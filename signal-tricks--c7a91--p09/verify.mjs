import {readFile} from 'node:fs/promises';
import {verifyCertificate} from './src/exchange.mjs';
try {
  if(process.argv.length!==3)throw Error('Usage: node verify.mjs certificate.json');
  const contents=await readFile(process.argv[2],'utf8');
  const proof=JSON.parse(contents),ticket=verifyCertificate(proof);
  console.log('Verified '+ticket.code+' · target '+ticket.target+' · minimum '+proof.minimum+' · '+proof.removed.length+' removal checks.');
} catch(error) {
  console.error(error.message);
  process.exitCode=1;
}
