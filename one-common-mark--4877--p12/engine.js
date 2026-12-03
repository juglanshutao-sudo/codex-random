/* Shared browser and Node model. The solver never receives an undamaged deck. */
(function (root) {
  'use strict';
  const range = n => Array.from({length:n}, (_, i) => i);
  function random(seed) {
    let h = 2166136261;
    for (const c of seed) h = Math.imul(h ^ c.codePointAt(0), 16777619);
    return () => {
      h = (h + 0x6d2b79f5) >>> 0;
      let t = Math.imul(h ^ h >>> 15, h | 1);
      t ^= t + Math.imul(t ^ t >>> 7, t | 61);
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function shuffle(arr, rand) {
    const a = [...arr];
    for (let i=a.length-1; i>0; i--) {
      const j = Math.floor(rand()*(i+1));
      [a[i],a[j]] = [a[j],a[i]];
    }
    return a;
  }
  function plane(q) {
    if (![2,3].includes(q)) throw Error('支持阶数 2 或 3');
    const r=range(q), lines=[];
    for (const slope of r) for (const intercept of r)
      lines.push([...r.map(x=>x*q+(slope*x+intercept)%q), q*q+slope]);
    for (const x of r) lines.push([...r.map(y=>x*q+y),q*q+q]);
    lines.push(range(q+1).map(d=>q*q+d));
    return lines;
  }
  const intersection=(a,b)=>a.filter(x=>b.includes(x));
  function inspect(cards) {
    const all=[];
    cards.forEach((a,i)=>cards.slice(i+1).forEach((b,k)=>{
      all.push({a:i,b:i+k+1,marks:intersection(a,b)});
    }));
    return all;
  }
  function replace(cards,{card,out,into},alphabet) {
    if (!cards[card]?.includes(out) || !alphabet.includes(into) || cards[card].includes(into))
      throw Error('请选择该牌上的旧印与该牌尚未使用的新印。');
    return cards.map((line,i)=>i===card ? line.map(x=>x===out?into:x) : [...line]);
  }
  function solutions(cards,alphabet,evidence=inspect(cards)) {
    const fits=[];
    const broken=evidence.filter(p=>p.marks.length!==1);
    cards.forEach((line,card)=>{
      if (!broken.every(p=>p.a===card || p.b===card)) return;
      const adjacent=evidence.filter(p=>p.a===card || p.b===card)
        .map(p=>cards[p.a===card?p.b:p.a]);
      for (const out of line) for (const into of alphabet) {
        if (line.includes(into)) continue;
        const next=line.map(x=>x===out?into:x);
        if (adjacent.every(x=>intersection(next,x).length===1)) fits.push({card,out,into});
      }
    });
    return fits;
  }
  // Walk the notebook in the player's order. Only the newly witnessed pair
  // can rule out a move which was compatible with every previous entry.
  function deductions(cards, alphabet, evidence) {
    let remaining=solutions(cards,alphabet,[]);
    const steps=[];
    for (const pair of evidence) {
      const before=remaining.length, next=[];
      let example=null;
      for (const move of remaining) {
        const adjusted=index=>index===move.card
          ? cards[index].map(mark=>mark===move.out?move.into:mark)
          : cards[index];
        const marks=intersection(adjusted(pair.a),adjusted(pair.b));
        if (marks.length===1) next.push(move);
        else if (!example) example={move,marks};
      }
      remaining=next;
      steps.push({a:pair.a,b:pair.b,before,after:next.length,example,
        possibleCards:[...new Set(next.map(m=>m.card))]});
    }
    return {steps,remaining};
  }
  function make(seed,level=0) {
    seed=typeof seed==='string' ? seed.trim() : '';
    if (!seed || [...seed].length>40 || ![0,1,2].includes(level))
      throw Error('种子需要 1 至 40 个字符；关卡范围为 1 至 3。');
    const order=level===2?3:2, rand=random(seed+'|'+level), clean=plane(order);
    const alphabet=shuffle(range(13),rand).slice(0,clean.length).sort((a,b)=>a-b);
    const mapping=shuffle(alphabet,rand);
    const cards=shuffle(clean,rand).map(line=>shuffle(line.map(k=>mapping[k]),rand));
    const line=cards[Math.floor(rand()*cards.length)];
    const slot=Math.floor(rand()*line.length);
    line[slot]=shuffle(alphabet.filter(s=>!line.includes(s)),rand)[0];
    const pairs=inspect(cards);
    if (solutions(cards,alphabet,pairs).length!==1) throw Error('此案没有唯一修复。');
    return {cards,alphabet,pairs,order,seed,level};
  }
  const api={make,plane,inspect,replace,solutions,intersection,deductions};
  if (typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Imprint=api;
})(globalThis);
