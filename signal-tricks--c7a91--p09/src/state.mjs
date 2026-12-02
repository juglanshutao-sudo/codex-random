import {readTicket} from './exchange.mjs';
import {DEALS} from './deals.mjs';
import {solve,replay,compatible,analyze,bits} from './solver.mjs';
export const books=new Map(DEALS.map(d=>[d.id,solve(d)]));
export const officialMask=d=>analyze(books.get(d.id),d.target).masks[0];
export const blankDeal=d=>({route:[],draft:[],target:d.target,mask:(1<<d.hand.length)-1,editing:false,solved:null,records:{}});
export const fresh=()=>({version:1,id:DEALS[0].id,mode:'play',shared:null,deals:Object.fromEntries(DEALS.map(d=>[d.id,blankDeal(d)]))});
export function validRoute(d,r,full=false) {
 try {return Array.isArray(r) && (!full || r.length===d.hand.length) && !!replay(d,r);}
 catch {return false;}
}
export function validMask(d,m) {return Number.isInteger(m) && m>=0 && m<(1<<d.hand.length);}
export function restore(raw) {
 const base=fresh();
 if(!raw || raw.version!==1) return base;
 if(DEALS.some(d=>d.id===raw.id))base.id=raw.id;
 if(raw.mode==='compose')base.mode='compose';
 for(const d of DEALS){
   const old=raw.deals?.[d.id],s=base.deals[d.id],book=books.get(d.id);
   if(!old || typeof old!=='object')continue;
   if(validRoute(d,old.route))s.route=old.route;
   if(validRoute(d,old.draft))s.draft=old.draft;
   if(book.has(old.target) && validMask(d,old.mask)){s.target=old.target;s.mask=old.mask;}
   s.editing=old.editing===true && s.draft.length<d.hand.length;
   if(validRoute(d,old.solved,true) && replay(d,old.solved).pattern===d.target)s.solved=old.solved;
   for(const [t,m] of Object.entries(old.records||{})){
     if(book.has(t)&&validMask(d,m)&&compatible(book,t,m).length===1)s.records[t]=m;
   }
 }
 if(raw.shared) {
   try {
     const ticket=readTicket(raw.shared.code),d=DEALS.find(x=>x.id===ticket.id);
     if(ticket.id===base.id) {
       base.shared={...ticket,route:[],solved:null};
       if(validRoute(d,raw.shared.route))base.shared.route=raw.shared.route;
       if(validRoute(d,raw.shared.solved,true)&&replay(d,raw.shared.solved).pattern===ticket.target)base.shared.solved=raw.shared.solved;
     }
   } catch { /* Invalid incoming tickets do not affect station saves. */ }
 }
 return base;
}
export function recordContract(d,state){
 if(compatible(books.get(d.id),state.target,state.mask).length!==1)return false;
 let previous=state.records[state.target];
 if(previous===undefined || bits(state.mask)<bits(previous))state.records[state.target]=state.mask;
 return true;
}
