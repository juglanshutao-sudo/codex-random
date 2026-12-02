/* A record stores only decisions. Scores, arrivals and rivals are recomputed. */
(function (root) {
  'use strict';
  const rounds = 6;
  const routes = ['松岬灯塔','枞林水磨','云脊星台'];
  const policies = {
    tariff: ['逐件派','优先争夺积件多的路线，偶尔在小站抢先。'],
    tracker: ['追迹派','从上一班的公开派单推测你会在哪些站加码。']
  };
  const sum = values => values.reduce((a,b) => a+b,0);
  function randomStream(key) {
    let h = 2166136261;
    for (const char of key) h = Math.imul(h ^ char.charCodeAt(0), 16777619);
    return () => {
      h = (h + 0x6D2B79F5) >>> 0;
      let z = Math.imul(h ^ h >>> 15, 1 | h);
      z ^= z + Math.imul(z ^ z >>> 7, 61 | z);
      return ((z ^ z >>> 14) >>> 0) / 4294967296;
    };
  }
  function record(seed = 'NORTH-17', policy = 'tariff') {
    if (typeof seed !== 'string' || !/^[A-Z0-9-]{1,24}$/.test(seed)) throw Error('局号须为 1–24 位大写字母、数字或短横线。');
    if (!Object.hasOwn(policies, policy)) throw Error('未知的对手策略。');
    return {format:'rival-posthouses/1',seed,policy,bids:[]};
  }
  function validBid(bid,cap) {
    return Array.isArray(bid) && bid.length === 3 && Array.from(bid).every(n=>Number.isInteger(n) && n>=0) && sum(bid)<=cap;
  }
  function fatigue(bid) { return Math.max(0,Math.max(...bid)-3); }
  function arrivals(seed,round) {
    const rng = randomStream(seed + '/letters/' + round);
    return routes.map(()=>1 + Math.floor(rng()*5));
  }
  function rivalBid(seed,policy,round,loads,cap,last) {
    const rng = randomStream(seed + '/' + policy + '/office/' + round);
    // Sample plausible opposing bids once. All candidates face the same samples.
    const forecasts = Array.from({length:12},()=>{
      const estimate = loads.map((load,i) => {
        const demand = 0.7 + load*0.29;
        const memory = policy==='tracker' && last ? last[i]*0.8+0.55 : demand;
        return memory * (0.38 + 1.35*rng());
      });
      const strength = last ? 8-fatigue(last) : 8;
      const scale = strength/sum(estimate);
      return estimate.map(v=>Math.floor(v*scale));
    });
    let best = null, top = -Infinity;
    for (let a=0;a<=cap;a++) for(let b=0;b<=cap-a;b++) for(let c=0;c<=cap-a-b;c++) {
      const bid = [a,b,c];
      let score = 0;
      for (const guess of forecasts) {
        for(let i=0;i<3;i++) score += loads[i] * Math.sign(bid[i]-guess[i]);
      }
      score = score/forecasts.length - (round<rounds ? 0.62*fatigue(bid) : 0) + rng()*.62;
      if(score>top) { top=score; best=bid; }
    }
    return best;
  }
  function state(log) {
    if (!log || log.format!=='rival-posthouses/1' || !Array.isArray(log.bids) || log.bids.length>rounds) throw Error('不是有效的六班投递记录。');
    record(log.seed,log.policy);
    if (typeof log.seed!=='string' || typeof log.policy!=='string') throw Error('战报缺少局号或对手策略。');
    let carry=[0,0,0], capacity=[8,8], score=[0,0], last=null;
    const history=[];
    for(let round=1;round<=rounds;round++) {
      const fresh=arrivals(log.seed,round), loads=fresh.map((x,i)=>x+carry[i]);
      const rival=rivalBid(log.seed,log.policy,round,loads,capacity[1],last);
      const desk={round,fresh,loads,carry,capacity,score,rival};
      if(round>log.bids.length) return {history,desk,score,carry,done:false};
      const bid=log.bids[round-1];
      if(!validBid(bid,capacity[0])) throw Error('第 '+round+' 班的派单超额或格式错误。');
      const gains=[0,0], outcomes=[];
      carry=loads.map((value,i)=>{
        const winner=Math.sign(bid[i]-rival[i]); outcomes.push(winner);
        if(winner===0) return value;
        gains[winner===1 ? 0 : 1] += value; return 0;
      });
      score=score.map((n,i)=>n+gains[i]);
      capacity=[8-fatigue(bid),8-fatigue(rival)];
      history.push({...desk,bid:[...bid],gains,outcomes,afterScore:score,afterCarry:carry,afterCapacity:capacity});
      last=bid;
    }
    return {history,score,carry,desk:null,done:true};
  }
  function submit(log,bid) {
    const old=state(log);
    if(old.done || !validBid(bid,old.desk.capacity[0])) throw Error('派单不在本班运力范围内。');
    return {...log,bids:[...log.bids,[...bid]]};
  }
  function transferOptions(shift) {
    const bins=[...shift.bid,shift.capacity[0]-sum(shift.bid)], options=[];
    for(let from=0;from<bins.length;from++) for(let to=0;to<bins.length;to++) {
      if(from===to || !bins[from]) continue;
      const trial=[...bins]; trial[from]--; trial[to]++;
      const bid=trial.slice(0,3), trialGains=[0,0];
      const outcomes=bid.map((n,i)=>Math.sign(n-shift.rival[i]));
      outcomes.forEach((sign,i)=>{if(sign)trialGains[sign>0?0:1]+=shift.loads[i];});
      options.push({from,to,bid,outcomes,gains:trialGains,nextCapacity:8-fatigue(bid)});
    }
    return options;
  }
  function report(log) {
    const s=state(log);
    return {...log,report:{houses:['青燕邮局','朱鹭邮局'],routes:[...routes],delivered:s.score,awaiting:s.carry,shifts:s.history}};
  }
  const api={rounds,routes,policies,sum,record,state,validBid,fatigue,submit,report,transferOptions};
  if(typeof module==='object' && module.exports) module.exports=api;
  else root.Posthouses=api;
})(globalThis);
