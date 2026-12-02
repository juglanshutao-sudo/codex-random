import {DEALS} from './deals.mjs';
import {analyze,bits,compatible,replay,solve} from './solver.mjs';

// ST1 fixes the three public stations and their card order. Dots hide open outcomes.
export function readTicket(input) {
  if(typeof input!=='string'||input.length>80) throw Error('Enter a short ST1 ticket code.');
  const code=input.trim().toUpperCase();
  const parts=/^ST1-([A-Z]+)-([WL.]{1,7})$/.exec(code);
  if(!parts) throw Error('Use the format ST1-STATION-WL… with periods for open tricks.');
  const [,name,clues]=parts, deal=DEALS.find(d=>d.id.toUpperCase()===name);
  if(!deal||clues.length!==deal.hand.length) throw Error('Unknown station or wrong number of tricks.');
  const book=solve(deal);
  const matches=[...book.keys()].filter(p=>[...clues].every((c,i)=>c==='.'||p[i]===c));
  if(!matches.length) throw Error('These clues have no legal solution.');
  if(matches.length!==1) throw Error('These clues allow multiple winner sequences.');
  const mask=[...clues].reduce((m,c,i)=>c==='.'?m:m|(1<<i),0);
  return {code,id:deal.id,target:matches[0],mask};
}
export function writeTicket(deal,target,mask) {
  if(!Number.isInteger(mask)||mask<0||mask>=2**deal.hand.length||!solve(deal).has(target))throw Error('Invalid target or clue positions.');
  const code='ST1-'+deal.id.toUpperCase()+'-'+[...target].map((c,i)=>mask&(1<<i)?c:'.').join('');
  return readTicket(code).code;
}
function proofFor(code) {
  const ticket=readTicket(code);
  const deal=DEALS.find(d=>d.id===ticket.id),book=solve(deal);
  return {ticket,deal,book,minimum:analyze(book,ticket.target).minimum};
}
export function makeCertificate(code) {
  const {ticket,book,minimum}=proofFor(code),{target,mask}=ticket;
  const removed=[];
  for(let i=0;i<target.length;i++)if(mask&(1<<i)) {
    const alternatives=compatible(book,target,mask^(1<<i)).filter(p=>p!==target);
    const other=alternatives[0];
    removed.push({trick:i+1,alternatives:alternatives.length,route:other?book.get(other).route:null});
  }
  return {format:'signal-tricks-proof/1',ticket:ticket.code,target,clues:bits(mask),minimum,
    reachable:book.size,solution:book.get(target).route,removed};
}
export function verifyCertificate(proof) {
  if(!proof||proof.format!=='signal-tricks-proof/1')throw Error('Unknown certificate format.');
  const {ticket,deal,book,minimum}=proofFor(proof.ticket);
  if(proof.target!==ticket.target||proof.minimum!==minimum||proof.reachable!==book.size||proof.clues!==bits(ticket.mask)) throw Error('Incorrect solution or proof counts.');
  if(replay(deal,proof.solution).pattern!==ticket.target) throw Error('Solution hand does not produce the target.');
  if(!Array.isArray(proof.removed)||proof.removed.length!==proof.clues) throw Error('Incomplete removal analysis.');
  const seen=new Set();
  for(const entry of proof.removed) {
    if(!entry||!Number.isInteger(entry.trick)||entry.trick<1||entry.trick>deal.hand.length||seen.has(entry.trick)) throw Error('Invalid or duplicate trick.');
    const bit=1<<(entry.trick-1);
    if(!(ticket.mask&bit)) throw Error('Removal analysis names an open trick.');
    seen.add(entry.trick);
    const alternatives=compatible(book,ticket.target,ticket.mask^bit).filter(p=>p!==ticket.target);
    if(entry.alternatives!==alternatives.length) throw Error('Incorrect alternative count.');
    if(alternatives.length) {
      if(!alternatives.includes(replay(deal,entry.route).pattern)) throw Error('Counterexample does not satisfy the remaining clues.');
    } else if(entry.route!==null) throw Error('Redundant clue has no counterexample.');
  }
  return ticket;
}
