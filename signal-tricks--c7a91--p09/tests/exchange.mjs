import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {DEALS} from '../src/deals.mjs';
import {readTicket,writeTicket,makeCertificate,verifyCertificate} from '../src/exchange.mjs';
// Ground truth was built by full permutations using an independent rule implementation.
const truth=JSON.parse(readFileSync(new URL('../evidence/v0-enumeration.json',import.meta.url)));
const rows=[];
for (const deal of DEALS) {
  const data=truth.find(r=>r.id===deal.id),n=deal.hand.length;
  let unique=0,none=0,ambiguous=0,removalChecks=0;
  for(let k=0;k<3**n;k++) {
    const alphabet='.WL';
    const clues=k.toString(3).padStart(n,'0').split('').map(d=>alphabet[Number(d)]).join('');
    const matches=data.trials.filter(t=>[...clues].every((c,i)=>c==='.'||t.target[i]===c));
    const code='ST1-'+deal.id.toUpperCase()+'-'+clues;
    if(matches.length!==1) {
      assert.throws(()=>readTicket(code),matches.length?/multiple/:/no legal/);
      if(matches.length)ambiguous++;else none++;
      continue;
    }
    unique++;
    const t=matches[0],ticket=readTicket(code.toLowerCase());
    assert.equal(ticket.target,t.target);
    assert.equal(writeTicket(deal,t.target,ticket.mask),code);
    const cert=makeCertificate(code);
    assert.equal(cert.minimum,t.min);
    assert.deepEqual(verifyCertificate(JSON.parse(JSON.stringify(cert))),ticket);
    for(const e of cert.removed) {
      const other=data.trials.filter(x=>x.target!==t.target && [...clues].every((c,i)=>i===e.trick-1||c==='.'||c===x.target[i]));
      assert.equal(e.alternatives,other.length);removalChecks++;
    }
  }
  rows.push({station:deal.id,all:3**n,unique,ambiguous,impossible:none,removalChecks});
}
const code='ST1-NORTH-WL...',sample=makeCertificate(code);
const altered=[{...sample,minimum:1},{...sample,solution:[]},{...sample,removed:[]},
  {...sample,removed:sample.removed.map(()=>sample.removed[0])},
  {...sample,removed:sample.removed.map(e=>({...e,route:sample.solution}))}];
for(const proof of altered)assert.throws(()=>verifyCertificate(proof));
for(const invalid of [null,'ST2-NORTH-WL...','ST1-FAKE-WL...','ST1-NORTH-WL','<img>','X'.repeat(81)])assert.throws(()=>readTicket(invalid));
console.log(JSON.stringify({rows,invalidFormats:6,tamperedCertificates:altered.length},null,2));
