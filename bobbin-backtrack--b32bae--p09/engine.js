/* Four adjacent positions meet at each pin. All public step/position indices are 1-based. */
(function (root) {
  'use strict';
  const palette = {
    松绿:'#237b6a', 赭红:'#b4513a', 金棕:'#aa7824', 靛蓝:'#526e9f',
    紫灰:'#83657d', 墨灰:'#575c57', 亚麻:'#958c77'
  };
  const modes = ['id','color','topId','topColor','direction'];
  const ensure = (ok, message) => { if (!ok) throw new Error(message); };
  const bounded = (n, min, max) => Number.isInteger(n) && n >= min && n <= max;
  const identity = i => String.fromCharCode(65+i);
  const key = q => [q.step,q.mode,q.slot].join('/');
  function flatten(c) {
    return c.pins.flatMap((p, i) => [...p.ops].map((op, j) =>
      ({pin:i, local:j+1, op, start:p.start, name:p.name})));
  }
  function validate(c) {
    ensure(c && c.schema === 'bobbin-backtrack/1', '题目版本不受支持。');
    ensure(typeof c.title==='string' && c.title.trim() && c.title.length<=64,'题名请使用 1 至 64 个字符。');
    ensure(Array.isArray(c.colors) && bounded(c.colors.length,4,12) && c.colors.length%2===0
      && c.colors.every(x=>Object.hasOwn(palette,x)), '选择 4 至 12 根偶数条线，并使用色表中的颜色。');
    ensure(Array.isArray(c.pins) && bounded(c.pins.length,1,24), '请填写 1 至 24 个固定针位。');
    c.pins.forEach(p=>{
      ensure(p && typeof p.name==='string' && p.name.trim() && p.name.length<=30, '针名请使用 1 至 30 个字符。');
      ensure(bounded(p.start,1,c.colors.length-3) && p.start%2===1, '相遇的两对线必须从奇数位置起，且在现有线数范围内。');
      ensure(typeof p.ops==='string' && /^[CT]{1,24}$/.test(p.ops),'每针请输入 1 至 24 个 C 或 T。');
    });
    const plan=flatten(c);
    ensure(plan.length<=64 && bounded(c.confirmed,0,plan.length),'全谱最多 64 个动作，确认点必须落在谱内。');
    ensure(Array.isArray(c.checks) && c.checks.length<=2500 && Array.isArray(c.observations) && c.observations.length<=2500,'检查项或观测清单格式有误。');
    const validateQuery=q=>{
      ensure(q && modes.includes(q.mode) && bounded(q.step,1,plan.length),'记录中的检查点或观测方式有误。');
      const op=plan[q.step-1].op;
      const max=['id','color'].includes(q.mode)?c.colors.length:(op==='C'?1:2);
      ensure(bounded(q.slot,1,max),'记录位置超出此动作的范围。');
    };
    c.checks.forEach(validateQuery);
    ensure(new Set(c.checks.map(key)).size===c.checks.length,'可见检查点有重复。');
    c.observations.forEach(o=>{
      validateQuery(o);
      ensure(options(c,o).includes(o.value),'有观测使用了此题中不存在的编号、颜色或关系。');
    });
    ensure(new Set(c.observations.map(key)).size===c.observations.length,'同一检查项有重复观测。');
    return c;
  }
  function options(c,q) {
    if(q.mode==='direction') return ['左压右','右压左','无交叉'];
    const vals = q.mode==='id'||q.mode==='topId' ? c.colors.map((_,i)=>identity(i)) : [...new Set(c.colors)];
    return q.mode.startsWith('top') ? [...vals,'无交叉'] : vals;
  }
  function history(c,plan,skip) {
    let order=c.colors.map((_,i)=>i);
    const states=[order], layers=[[]];
    plan.forEach(({start,op},i)=>{
      const next=order.slice(), crossings=[];
      const a=start-1;
      const pairs=op==='C'?[[a+1,a+2]]:[[a+1,a],[a+3,a+2]];
      if(i+1!==skip) pairs.forEach(([over,under])=>{
        crossings.push({over:order[over],under:order[under],overPos:over,underPos:under,
          direction:over<under?'左压右':'右压左'});
        [next[over],next[under]]=[order[under],order[over]];
      });
      states.push(next); layers.push(crossings); order=next;
    });
    return {skip, states, layers};
  }
  function observe(c,h,q) {
    if(q.mode==='id'||q.mode==='color') {
      const thread=h.states[q.step][q.slot-1];
      return q.mode==='id'?identity(thread):c.colors[thread];
    }
    const crossing=h.layers[q.step][q.slot-1];
    if(!crossing) return '无交叉';
    if(q.mode==='direction') return crossing.direction;
    return q.mode==='topId'?identity(crossing.over):c.colors[crossing.over];
  }
  function solve(c) {
    validate(c);
    const plan=flatten(c), correct=history(c,plan,0);
    const all=[correct,...plan.slice(c.confirmed).map((_,i)=>history(c,plan,c.confirmed+i+1))];
    const candidates=all.filter(h=>c.observations.every(o=>observe(c,h,o)===o.value));
    const known=new Set(c.observations.map(key));
    let next=null;
    for(const q of c.checks) {
      if(candidates.length<2 || known.has(key(q))) continue;
      const groups=new Map();
      for(const h of candidates) {
        const v=observe(c,h,q);
        groups.set(v,(groups.get(v)||0)+1);
      }
      const worst=Math.max(...groups.values());
      if(worst<candidates.length && (!next || worst<next.worst)) next={q,groups:[...groups],worst};
    }
    return {plan,correct,all,candidates,next};
  }
  // Each observation and the user's confirmed prefix are separately checkable claims.
  // Group histories by which claims would require a new look, including every tied set.
  function conflicts(c,result) {
    if(result.candidates.length) return null;
    const alternatives=result.all.slice();
    for(let skip=1;skip<=c.confirmed;skip++) alternatives.push(history(c,result.plan,skip));
    let minimum=Infinity;
    const groups=new Map();
    for(const h of alternatives){
      const prefix=h.skip>0 && h.skip<=c.confirmed;
      const mismatches=c.observations.filter(o=>observe(c,h,o)!==o.value);
      const score=mismatches.length+Number(prefix);
      if(score>minimum) continue;
      if(score<minimum){minimum=score;groups.clear();}
      const signature=JSON.stringify([prefix,mismatches.map(key)]);
      if(!groups.has(signature)) groups.set(signature,{prefix,mismatches,histories:[]});
      groups.get(signature).histories.push(h);
    }
    return {minimum,groups:[...groups.values()]};
  }
  function reverseCards(c,h) {
    const plan=flatten(c), out=[];
    for(let step=plan.length;step>c.confirmed;step--) {
      const move=plan[step-1];
      out.push({step,...move,skipped:step===h.skip,after:h.states[step-1].map(identity),
        crossings:h.layers[step].map(x=>({
          over:identity(x.over), under:identity(x.under), from:x.underPos+1, to:x.overPos+1,
          direction:x.direction==='左压右'?'右压左':'左压右'
        }))});
    }
    return out;
  }
  const api={palette,modes,key,identity,flatten,validate,history,observe,options,solve,conflicts,reverseCards};
  if(typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Lace=api;
})(globalThis);
