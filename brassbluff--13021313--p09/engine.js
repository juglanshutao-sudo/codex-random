'use strict';
const Brass = (() => {
  const YOU = 0, ROOK = 1;
  const levels = ['Apprentice','Guildmaster'];
  const words = ['','one','two','three','four','five','six','seven','eight'];
  const faces = ['','one','two','three','four','five','six'];
  const label = ({q,f}) => words[q]+' '+faces[f]+(q===1?'':f===6?'es':'s');
  const rank = bid => bid ? (bid.q-1)*6+bid.f : 0;
  function offers(bid) {
    return Array.from({length:48-rank(bid)}, (_,i)=>{
      const n=i+rank(bid);
      return {q:Math.floor(n/6)+1,f:n%6+1};
    });
  }
  function legal(bid,last){
    return bid && Number.isInteger(bid.q) && Number.isInteger(bid.f)
      && bid.q>=1 && bid.q<=8 && bid.f>=1 && bid.f<=6 && rank(bid)>rank(last);
  }
  function stream(key) {
    let h=2166136261;
    for(const char of key) h=Math.imul(h^char.charCodeAt(0),16777619)>>>0;
    return ()=>{
      h=(h+0x6D2B79F5)>>>0;
      let t=Math.imul(h^(h>>>15),1|h);
      t=(t+Math.imul(t^(t>>>7),61|t))^t;
      return ((t^(t>>>14))>>>0)/4294967296;
    };
  }
  function odds(known,unknown,{q,f}) {
    const need=q-known.filter(x=>x===f).length;
    if(need<=0) return 1;
    if(need>unknown) return 0;
    let mass=(5/6)**unknown, tail=0;
    for(let k=0;k<=unknown;k++){
      if(k>=need) tail+=mass;
      mass*= (unknown-k)/(k+1)/5;
    }
    return Math.min(1,tail);
  }
  function view(s,seat) {
    const r=s.round;
    return {
      hand:[...r.hands[seat]], seen:[...r.exposed[1-seat]],
      last:r.bid?{...r.bid}:null, seals:s.seals[seat], level:s.level,
      track:r.events.filter(e=>e.type==='bid').map(e=>({mine:e.who===seat,q:e.q,f:e.f}))
    };
  }
  function policy(v,random) {
    const expert=v.level===levels[1], known=v.hand.concat(v.seen);
    const p=bid=>odds(known,4-v.seen.length,bid);
    // A repeated opposing face is a public signal, discounted because it may be a bluff.
    const same=v.last && v.track.filter(b=>!b.mine && b.f===v.last.f).length;
    const belief=v.last?Math.min(1,p(v.last)+(expert&&p(v.last)>0&&p(v.last)<1?Math.min(.13,.05*same):0)):0;
    const legalBids=offers(v.last);
    if (v.last && v.seals && v.seen.length<4 && belief>.13 && belief<.80 && random()<(expert?.46:.18)) return {type:'inspect'};
    const ranked=legalBids.map(b=>{
      const prob=p(b);
      const openingTarget=v.last?.q??1;
      const pressure=Math.min(1,rank(b)/16);
      const score=prob*(expert?.78:.58)+pressure*.24-Math.max(0,b.q-openingTarget-1)*.20+random()*(expert?.22:.65);
      return {b,score,prob};
    }).sort((a,b)=>b.score-a.score);
    if(v.last){
      if(!ranked.length || belief<.10 || belief>.94 || ranked[0].prob<.085 ||
        random()<(expert?Math.abs(.5-belief)*1.13+.12:.25)){
        const threshold=expert?.5:.35+random()*.32;
        return {type:belief>=threshold?'vouch':'challenge'};
      }
    }
    return {type:'bid',...ranked[0].b};
  }
  function deal(s){
    const number=s.rounds.length+1;
    const rng=stream('pouches|'+s.seed+'|'+number);
    s.round={number,turn:number%2, bid:null, exposed:[[],[]],events:[],result:null,
      hands:Array.from({length:2},()=>Array.from({length:4},()=>1+Math.floor(rng()*6)))};
    s.phase='play';
  }
  function create(seed,level=levels[1]) {
    if(typeof seed!=='string'||!seed.trim()||seed.length>48||!levels.includes(level)) throw Error('Use a seed of 1–48 characters and a listed opponent.');
    const s={version:1,seed,level,standing:[3,3],seals:[2,2],rounds:[],moves:[]};
    deal(s); automate(s); return s;
  }
  function apply(s,action){
    const r=s.round,who=r.turn,other=1-who;
    if(s.phase!=='play') throw Error('This dispatch is settled.');
    switch(action?.type){
      case 'inspect': {
        const index=r.exposed[other].length;
        if(!s.seals[who] || index>=4) throw Error('No inspection seals remain.');
        const face=r.hands[other][index];
        r.exposed[other].push(face);s.seals[who]--;
        r.events.push({type:'inspect',who,face,index});
        break;
      }
      case 'bid':
        if(!legal(action,r.bid)) throw Error('Raise the quantity or choose a higher face at the same quantity.');
        r.bid={q:action.q,f:action.f,who};
        r.events.push({type:'bid',...r.bid}); r.turn=other; break;
      case 'vouch':
      case 'challenge': {
        if(!r.bid || r.bid.who===who) throw Error('Wait for a rival claim.');
        const actual=r.hands.flat().filter(die=>die===r.bid.f).length;
        const truth=actual>=r.bid.q, correct=(action.type==='vouch')===truth;
        const loser=correct?other:who;
        s.standing[loser]--;
        r.result={type:action.type,who,truth,actual,loser};
        r.events.push({...r.result});
        s.phase=s.standing[loser]===0?'end':'settled';
        break;
      }
      default: throw Error('Unknown move.');
    }
  }
  function automate(s) {
    while(s.phase==='play' && s.round.turn===ROOK){
      const r=s.round;
      const rng=stream('policy|'+s.seed+'|'+r.number+'|'+r.events.length);
      apply(s,policy(view(s,ROOK),rng));
    }
  }
  function move(s,a){
    if(a?.type==='next'){
      if(s.phase!=='settled') throw Error('Finish the current dispatch first.');
      s.rounds.push(s.round); deal(s);
    } else {
      if(s.round.turn!==YOU) throw Error('The Rook has the desk.');
      apply(s,a);
    }
    s.moves.push(a.type==='bid'?{type:'bid',q:a.q,f:a.f}:{type:a.type});
    automate(s);
    return s;
  }
  function pack(s){return {version:1,seed:s.seed,level:s.level,moves:s.moves};}
  function replay(record){
    if(record?.version!==1||!Array.isArray(record.moves)||record.moves.length>270) throw Error('Unrecognized match record.');
    const s=create(record.seed,record.level);
    for(const a of record.moves) move(s,a);
    return s;
  }
  return {YOU,ROOK,levels,label,rank,offers,legal,stream,odds,view,policy,create,move,pack,replay};
})();
if(typeof module!=='undefined') module.exports=Brass;
