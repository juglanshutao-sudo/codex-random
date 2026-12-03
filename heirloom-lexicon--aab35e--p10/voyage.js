const Voyage = (function ferryVoyage(){
const intactId=id=>Number.isInteger(id)&&id>=0&&id<12;
function start(port,mode,seed){return {v:2,port,mode,seed,gen:0,phase:"learn",picks:[[],[],[]],pending:null}}
function valid(s){
 if(!s||s.v!==2||!Number.isInteger(s.port)||!Ferry.ports[s.port]||!Object.hasOwn(Ferry.modes,s.mode)||!Number.isInteger(s.seed)||s.seed<0||s.seed>999999||!Number.isInteger(s.gen)||s.gen<0||s.gen>2)return false;
 if(!Array.isArray(s.picks)||s.picks.length!==3||!s.picks.every((xs,g)=>Array.isArray(xs)&&xs.length<=4&&xs.every(intactId)&&(g<s.gen?xs.length===4:g>s.gen?xs.length===0:true)))return false;
 const n=s.picks[s.gen].length;
 if(s.phase==="preview"){return intactId(s.pending)&&n<4}
 if(s.pending!==null)return false;
 return ({learn:n===0,guess:n<4,ticket:n>0,tally:n===4,report:true})[s.phase]===true;
}
function layout(s){
 const serial=s.picks[s.gen].length;
 let x=(s.seed+1)^Math.imul(s.gen+1,0x9e3779b1)^Math.imul(serial+1,0x85ebca77)^Math.imul(s.port+1,0x27d4eb2d);
 const order=Ferry.all.slice();
 for(let i=order.length-1;i>0;i--){x=(Math.imul(x,1664525)+1013904223)>>>0;const j=Math.floor(x/4294967296*(i+1));[order[i],order[j]]=[order[j],order[i]]}
 return order;
}
function move(s,act,slot){
 const p=s.phase,answers=s.picks[s.gen];
 if(p==="learn"&&act==="hide")s.phase="guess";
 else if(p==="learn"&&act==="reveal")s.phase="report";
 else if(p==="guess"&&act==="pick"&&intactId(slot)){s.pending=layout(s)[slot];s.phase="preview"}
 else if(p==="preview"&&act==="undo"){s.pending=null;s.phase="guess"}
 else if(p==="preview"&&act==="lock"){answers.push(s.pending);s.pending=null;s.phase="ticket"}
 else if(p==="ticket"&&act==="file")s.phase=answers.length===4?"tally":"guess";
 else if(p==="tally"&&act==="next"){if(s.gen===2)s.phase="report";else{s.gen++;s.phase="learn"}}
 else return false;
 return true;
}
return {start,valid,layout,move};
})();
