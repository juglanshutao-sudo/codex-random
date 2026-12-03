/* Pure, deterministic game rules. Card ids encode sigil × rank. */
(function (root) {
  const suits = ['日轮','弯月','辰星'];
  const cards = Array.from({length:9}, (_,i) => i);
  const rules = [
    ['同纹相引','下一张与前驱的星纹相同。', (s,n)=>s===0],
    ['异纹相引','下一张与前驱的星纹不同。', (s,n)=>s!==0],
    ['同数相引','下一张与前驱的点数相同。', (s,n)=>n===0],
    ['异数相引','下一张与前驱的点数不同。', (s,n)=>n!==0],
    ['星纹顺行','沿 日 → 月 → 星 → 日 前进一步。', (s,n)=>s===1],
    ['星纹逆行','沿 日 → 星 → 月 → 日 前进一步。', (s,n)=>s===2],
    ['点数顺行','沿 1 → 2 → 3 → 1 前进一步。', (s,n)=>n===1],
    ['点数逆行','沿 1 → 3 → 2 → 1 前进一步。', (s,n)=>n===2],
    ['单项交替','星纹、点数恰好改变一项。', (s,n)=>(s===0)!==(n===0)],
    ['双项交替','星纹和点数必须同时改变。', (s,n)=>s!==0 && n!==0],
  ];
  const all = rules.map((_,i)=>i);
  const suit = c=>Math.floor(c/3);
  const rank = c=>c%3 + 1;
  const name = c=>suits[suit(c)]+' '+rank(c);
  const predicts = (r,a,b)=>rules[r][2]((suit(b)-suit(a)+3)%3,(rank(b)-rank(a)+3)%3);
  const agrees = (r,e)=>predicts(r,e.a,e.b)===e.yes;
  const possible = g=>all.filter(r=>g.evidence.every(e=>agrees(r,e)));
  const last = g=>g.line[g.line.length-1];
  function partition(pool, predecessor, card) {
    const pass=[], reject=[];
    for (const rule of pool) {
      const group=predicts(rule,predecessor,card) ? pass : reject;
      group.push(rule);
    }
    return {pass,reject};
  }
  function random(seed) {
    let x=seed>>>0;
    return ()=>{ x=(x+0x6d2b79f5)>>>0; let t=Math.imul(x^(x>>>15),1|x);
      t=(t+Math.imul(t^(t>>>7),61|t))^t; return ((t^(t>>>14))>>>0)/4294967296; };
  }
  function create(seed) {
    if (!Number.isSafeInteger(seed) || seed<0 || seed>999999) throw Error('局号范围 0–999999');
    const roll=random(seed), pick=arr=>arr[Math.floor(roll()*arr.length)];
    const secret=pick(all), a=pick(cards);
    const setups=[];
    for (const b of cards) for (const c of cards) for (const d of cards) {
      if (a===b || b===c || !predicts(secret,a,b) || !predicts(secret,b,c) || predicts(secret,a,d)) continue;
      const evidence=[{a,b:d,yes:false,at:0,source:'opening'}, {a,b,yes:true,at:0,source:'opening'}, {a:b,b:c,yes:true,at:1,source:'opening'}];
      const count=possible({evidence}).length;
      if (count>=3 && count<=5) setups.push({line:[a,b,c],evidence});
    }
    if (!setups.length) throw Error('无有效开局');
    const {line,evidence}=pick(setups);
    return {seed,secret,line,evidence,trials:6,seals:2,status:'open',actions:[],lastMessage:''};
  }
  function counterexample(g, guess) {
    const a=last(g), pool=possible(g);
    const options=cards.filter(b=>predicts(guess,a,b)!==predicts(g.secret,a,b));
    // Prefer new, informative observations with a stable card-id tie break.
    function score(b) {
      const e={a,b,yes:predicts(g.secret,a,b)};
      return (g.evidence.some(x=>x.a===a && x.b===b)?100:0)+pool.filter(r=>agrees(r,e)).length;
    }
    return options.sort((b,c)=>score(b)-score(c))[0];
  }
  function move(g,action) {
    if (g.status!=='open') throw Error('本局已结束');
    const a=last(g), at=g.line.length-1, value=action.value;
    const record={kind:action.kind,value};
    if (action.compare !== undefined) {
      const pair=action.compare, candidates=possible(g);
      if (action.kind!=='test' || !Array.isArray(pair) || pair.length!==2 ||
          pair[0]===pair[1] || !pair.every(r=>candidates.includes(r))) {
        throw Error('待比较的假说必须为两条不同的相容规则');
      }
      record.compare=[...pair];
    }
    if (action.kind==='test') {
      if (!cards.includes(value)||g.trials===0) throw Error('试牌不可用');
      const b=value, yes=predicts(g.secret,a,b);
      g.evidence.push({a,b,yes,at,source:'test'});
      if (yes) g.line.push(b);
      g.trials--;
      g.lastMessage=name(b)+(yes?' 通过，成为新的前驱。':' 拒绝，前驱仍是 '+name(a)+'。');
    } else if (action.kind==='claim') {
      if (!all.includes(value)||g.seals===0) throw Error('假说不可用');
      g.seals--;
      if (value===g.secret) {
        g.status='won'; g.lastMessage='规则成立：'+rules[value][0]+'。';
      } else {
        const b=counterexample(g,value),yes=predicts(g.secret,a,b);
        g.evidence.push({a,b,yes,at,source:'judge',guess:value});
        g.lastMessage='「'+rules[value][0]+'」被否证。'+name(a)+' → '+name(b)+' 应判'+(yes?'通过':'拒绝')+'。';
        if (!g.seals) g.status='lost';
      }
    } else throw Error('未知动作');
    g.actions.push(record);
    return g;
  }
  function replay(seed,actions) {
    const g=create(seed);
    if (!Array.isArray(actions)||actions.length>8) throw Error('局谱动作无效');
    for (const act of actions) move(g,act);
    return g;
  }
  const api={suits,cards,rules,all,suit,rank,name,predicts,agrees,possible,partition,last,create,move,replay};
  if (typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Induction=api;
})(globalThis);
