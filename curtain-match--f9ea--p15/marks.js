"use strict";
// Read raw-start marks independently of the optimizer. Reconstruct finished
// seam phases from what is physically marked on the roll, in hanging order.
const Chalk = (() => {
  const T = 400;
  function check(job,starts,planner) {
    const {panels,r,h,a,b,initial,roll,shift,anchor}=planner.prepare(job);
    if(!Array.isArray(starts)||starts.length!==panels.length)
      throw Error("Enter one start per hanging width, P01 first ("+panels.length+" values).");
    const phase=x=>((x%r)+r)%r;
    // At an exact half-period, either sign has the same magnitude; prefer +.
    const shortest=x=>{const n=phase(x);return n>r/2?n-r:n;};
    const cuts=starts.map((raw,i)=>{
      if(typeof raw!=="number"||!Number.isFinite(raw)||raw<0||raw>10000000||
          Math.abs(raw*T-Math.round(raw*T))>.000001)
        throw Error("P"+String(i+1).padStart(2,"0")+" needs a nonnegative start in mm on the 0.0025 mm calculation grid (maximum 10,000,000 mm).");
      const start=Math.round(raw*T), left=phase(initial+start+a);
      return {panel:i+1,start:start/T,end:(start+a+h+b)/T,left:left/T,right:phase(left+shift)/T};
    });
    const violations=[], seams=[];
    const err=shortest(Math.round(cuts[0].left*T)-anchor)/T;
    if(err) violations.push({kind:"heading",panel:1,difference:err});
    for(let i=1;i<cuts.length;i++){
      const prev=cuts[i-1],next=cuts[i];
      const diff=shortest(Math.round(next.left*T)-Math.round(prev.right*T))/T;
      const seam={from:prev.panel,to:next.panel,left:next.left,right:prev.right,difference:diff};
      seams.push(seam);
      if(diff) violations.push({kind:"join",...seam});
    }
    for(let i=0;i<cuts.length;i++){
      const p=cuts[i], over=Math.round(p.end*T)-roll;
      if(over>0) violations.push({kind:"overrun",panel:p.panel,amount:over/T});
      for(const q of cuts.slice(i+1)){
        const overlap=Math.round(Math.min(p.end,q.end)*T)-Math.round(Math.max(p.start,q.start)*T);
        if(overlap>0) violations.push({kind:"overlap",from:p.panel,to:q.panel,amount:overlap/T});
      }
    }
    return {unit:"mm",ok:violations.length===0,shift:shift/T,cuts,seams,violations};
  }
  return {check};
})();
if(typeof module==="object" && module.exports) module.exports=Chalk;
