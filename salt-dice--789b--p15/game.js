'use strict';
const Salt = (() => {
  const regions = [
    { name:'白芦滩', en:'REED FLAT', counts:[7,3,0,2], ink:'#437e78' },
    { name:'玫瑰阶', en:'ROSE TERRACE', counts:[3,4,2,3], ink:'#a76052' },
    { name:'断层井', en:'FAULT WELL', counts:[1,3,4,4], ink:'#535c76' }
  ];
  const types = ['盐花','晶簇','盐核','塌陷'];
  const gains = [1,3,6,0];
  const modes = {
    calm:{name:'初探', quota:17, shifts:5, sieves:3, extra:0},
    charter:{name:'合同', quota:22, shifts:4, sieves:2, extra:0},
    gale:{name:'风季', quota:25, shifts:4, sieves:1, extra:1}
  };
  function rng(seed) {
    let v = 2166136261;
    for (const c of seed) v = Math.imul(v ^ c.charCodeAt(0),16777619);
    return function() {
      v = (v+0x6d2b79f5)>>>0;
      let z = Math.imul(v ^ v>>>15,1|v);
      z ^= z + Math.imul(z ^ z>>>7,61|z);
      return (z ^ z>>>14)>>>0;
    };
  }
  function shuffled(seed, counts) {
    const rnd=rng(seed);
    const bag=counts.flatMap((n,i)=>Array(n).fill(i));
    for(let i=bag.length-1;i>0;i--) {
      const bound=0x100000000-0x100000000%(i+1);
      let r;
      do { r=rnd(); } while(r>=bound);
      const j=r%(i+1);
      [bag[i],bag[j]]=[bag[j],bag[i]];
    }
    return bag;
  }
  function initial(seed,mode='charter') {
    if(typeof seed!=='string' || !/^[A-Za-z0-9_-]{1,32}$/.test(seed) || typeof mode!=='string' || !Object.hasOwn(modes,mode)) throw Error('种子或难度不合规则');
    const m=modes[mode];
    const bags=regions.map((r,i)=>shuffled(seed+'|'+i, r.counts.map((n,t)=>n+(t===3?m.extra:0))));
    return {seed,mode,bags,zone:0,locked:false,shift:1,routeStart:0,bank:0,load:0,sieves:m.sieves,
      done:false,actions:[],events:[],ledger:[]};
  }
  function census(s,zone=s.zone) {
    return s.bags[zone].reduce((acc,t)=>(acc[t]++,acc),[0,0,0,0]);
  }
  // Numerators for expected recoverable holdings after just one action.
  // Enumeration includes loss of the entire held load on each unguarded fault.
  function outlook(s,zone=s.zone) {
    const counts=census(s,zone);
    const n=counts.reduce((a,b)=>a+b,0);
    const gain=counts.reduce((a,b,t)=>a+b*gains[t],0);
    return {n,fault:counts[3],draw:gain+s.load*(n-counts[3]),sieve:gain+s.load*n,bank:s.load*n};
  }
  function settle(s,reason) {
    const lost=reason==='fault'?s.load:0;
    const kept=reason==='fault'?0:s.load;
    s.bank+=kept;
    s.ledger.push({shift:s.shift,zone:s.zone,reason,kept,lost});
    s.load=0;
    s.locked=false;
    if(s.shift===modes[s.mode].shifts || s.bags.every(b=>!b.length)) s.done=true;
    else {
      s.shift++;
      if(!s.bags[s.zone].length) s.zone=s.bags.findIndex(b=>b.length);
      s.routeStart=s.zone;
    }
  }
  function step(s,action) {
    if(s.done) throw Error('航程已结束');
    if(['z0','z1','z2'].includes(action)) {
      const zone=Number(action[1]);
      if(s.locked || !s.bags[zone].length || zone===s.zone) throw Error('当前无法切换到这个区');
      s.zone=zone;
      if(s.actions.at(-1)?.startsWith('z')) s.actions.pop();
      if(zone!==s.routeStart) s.actions.push(action);
      return s;
    } else if(action==='bank') {
      if(!s.locked || !s.load) throw Error('没有可以封存的盐样');
      s.events.push({shift:s.shift,zone:s.zone,action,amount:s.load});
      settle(s,'bank');
    } else if(action==='draw' || action==='sieve') {
      if(!s.bags[s.zone].length || (action==='sieve' && !s.sieves)) throw Error('样袋或筛料已用尽');
      if(action==='sieve') s.sieves--;
      s.locked=true;
      const token=s.bags[s.zone].pop();
      s.events.push({shift:s.shift,zone:s.zone,action,token,prior:s.load});
      if(token===3 && action==='draw') settle(s,'fault');
      else {
        s.load+=gains[token];
        if(!s.bags[s.zone].length) settle(s,'empty');
      }
    } else throw Error('未知动作');
    s.actions.push(action);
    return s;
  }
  function pack(s) {
    return {format:'salt-expedition/1',seed:s.seed,mode:s.mode,actions:[...s.actions]};
  }
  function restore(data) {
    if(!data || typeof data.mode!=='string' || data.format!=='salt-expedition/1' || !Array.isArray(data.actions) || data.actions.length>512) throw Error('无法读取这份航记');
    const s=initial(data.seed,data.mode);
    for(const a of data.actions) step(s,a);
    return s;
  }
  return {regions,types,gains,modes,initial,census,outlook,step,pack,restore};
})();
if(typeof module!=='undefined') module.exports=Salt;
