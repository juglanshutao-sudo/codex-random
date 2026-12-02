// Fixed bidding policies observe only the three revealed plates and public hands.
const {fresh,replay}=require('./game.js');
function perms(rest){return rest.length?rest.flatMap(x=>perms(rest.filter(y=>y!==x)).map(t=>[x,...t])):[[]];}
const orders=perms([1,2,3,4,5,6]).filter((_,i)=>i%29===0);
function bid(hand,style,preview){
  const [now,...next]=preview;
  const target=style==='face'?now:now>=Math.max(...next)?6:Math.min(...preview)===now?1:3;
  return [...hand].sort((a,b)=>Math.abs(a-target)-Math.abs(b-target)||a-b)[0];
}
function choose(policy,side,handA,handB,seal){
  if(policy==='bank')return 'bank';
  let aWins=0;
  for(const x of handA)for(const y of handB)if(x>y||(x===y&&seal==='A'))aWins++;
  const n=handA.length*handB.length;
  if(policy==='threshold'&&Math.max(aWins,n-aWins)*3<=n*2)return 'bank';
  return aWins*2===n?side:aWins*2>n?'A':'B';
}
console.log('order,style_A,style_B,policy_A,policy_B,first_seal,A,B,hits,misses,banks');
for(const order of orders)for(const swap of [false,true])for(const seal of ['A','B'])
for(const policyA of ['bank','rack','threshold'])for(const policyB of ['bank','rack','threshold']){
  const styleA=swap?'face':'preview',styleB=swap?'preview':'face',log=fresh(order,seal);
  for(let i=0;i<6;i++){
    const state=replay(log),peek=order.slice(i,i+3);
    const a=bid(state.hand.A,styleA,peek),b=bid(state.hand.B,styleB,peek);
    const trial=replay({...log,rounds:[...log.rounds,{a,b,action:'bank'}]});
    const owner=trial.rows[i].winner;
    const action=i===5?'bank':choose(owner==='A'?policyA:policyB,owner,trial.hand.A,trial.hand.B,trial.seal);
    log.rounds.push({a,b,action});
  }
  const state=replay(log), events=state.rows.flatMap(r=>r.payout);
  console.log([order.join(''),styleA,styleB,policyA,policyB,seal,state.score.A,state.score.B,
    ...['hit','miss','bank'].map(k=>events.filter(p=>p.kind===k).length)].join(','));
}
