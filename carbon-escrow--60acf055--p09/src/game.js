// One validated action per impression. Replaying the inputs reconstructs every asset.
const Carbon = (() => {
  const values = [1,2,3,4,5,6];
  const other = who => who === 'A' ? 'B' : 'A';
  function replay(log) {
    if (!log || log.format !== 'carbon-escrow/1' || !Array.isArray(log.order) ||
        log.order.length !== 6 || values.some(v => !log.order.includes(v))) throw Error('版序须含 1–6 各一次');
    if (!['A','B'].includes(log.seal)) throw Error('请选择起始持印者 A 或 B');
    if (!Array.isArray(log.rounds) || log.rounds.length>6) throw Error('局谱只容纳六轮');
    const hand={A:values.slice(),B:values.slice()},score={A:0,B:0},rows=[];
    let seal=log.seal,rack=null;
    for(const [i,m] of log.rounds.entries()){
      if (!m || !hand.A.includes(m.a) || !hand.B.includes(m.b)) throw Error(`第${i+1}轮竞价牌已用或不存在`);
      if (!['bank','A','B'].includes(m.action) || (i===5 && m.action!=='bank')) throw Error(`第${i+1}轮收版动作无效`);
      hand.A.splice(hand.A.indexOf(m.a),1); hand.B.splice(hand.B.indexOf(m.b),1);
      const winner=m.a===m.b ? seal : m.a>m.b?'A':'B';
      if(m.a===m.b)seal=other(seal);
      const payout=[];
      if(rack){
        const hit=rack.guess===winner, owner=hit?rack.owner:other(rack.owner);
        const amount=rack.value*(hit?2:1);
        score[owner]+=amount;
        payout.push({kind:hit?'hit':'miss',value:rack.value,owner,amount});
      }
      const value=log.order[i];
      rack=null;
      if(m.action==='bank'){score[winner]+=value;payout.push({kind:'bank',value,owner:winner,amount:value});}
      else rack={owner:winner,guess:m.action,value};
      rows.push({round:i+1,value,a:m.a,b:m.b,winner,action:m.action,seal,payout,score:{...score},rack});
    }
    return {rows,score,rack,hand,seal,done:rows.length===6};
  }
  function fresh(order=[4,2,6,1,5,3],seal='A'){ return {format:'carbon-escrow/1',order:[...order],seal,rounds:[]}; }
  function shuffled() {
    const order=values.slice();
    for(let i=5;i>0;i--){const j=Math.floor(Math.random()*(i+1));[order[i],order[j]]=[order[j],order[i]];}
    return order;
  }
  // Hold later actions fixed. Targets remain absolute A/B names even when the
  // selected winner had forecast their opponent. The original log is read-only.
  function compareDecision(log, round) {
    const original = replay(log);
    if (!original.done || !Number.isInteger(round) || round < 1 || round > 5)
      throw Error('请在完整对局中选择第 1–5 轮');
    const index = round - 1;
    const beforeNext = replay({...log, rounds:log.rounds.slice(0, round)});
    const row = original.rows[index];
    const possible = {A:0, B:0};
    for (const a of beforeNext.hand.A) {
      for (const b of beforeNext.hand.B) {
        const winner = a === b ? beforeNext.seal : a > b ? 'A' : 'B';
        possible[winner]++;
      }
    }
    const margin = score => score[row.winner] - score[other(row.winner)];
    const alternatives = ['bank', 'A', 'B'].map(action => {
      const rounds = log.rounds.map((move, i) => i === index ? {...move, action} : move);
      const score = replay({...log, rounds}).score;
      return {action, score, marginChange:margin(score) - margin(original.score)};
    });
    return {row, nextWinner:original.rows[round].winner, possible, alternatives};
  }
  return {replay,fresh,shuffled,compareDecision};
})();
if(typeof module!=='undefined')module.exports=Carbon;
