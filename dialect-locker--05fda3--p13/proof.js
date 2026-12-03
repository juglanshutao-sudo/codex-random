/* A card preserves a subset of the five-condition × two-root hypothesis space. */
(function (scope) {
  'use strict';
  const L=typeof module!=='undefined'&&module.exports ? require('./engine') : scope.Locker;
  const conditions=Object.keys(L.conditions);

  function build(file, opened) {
    const hypotheses=conditions.flatMap(condition=>L.allRoots(file).map(root=>({condition,root})));
    const full=(1<<hypotheses.length)-1;
    const cards=[];
    function add(id,label,record,group,accepts) {
      const mask=hypotheses.reduce((bits,h,i)=>accepts(h)?bits|(1<<i):bits,0);
      cards.push({id,label,record,group,mask});
    }
    file.rows.forEach(([name,old,observed],i)=>{
      add('r'+i,name,'*'+old+' → '+observed[1],'对音簿 · 旧签 → 芦汊',h=>
        L.derive(old,L.ruleFor(file,1,h.condition))===observed[1]);
    });
    file.seen.forEach((value,port)=>{
      add('p'+port,L.ports[port]+'词牌',value,'失物本名与补证',h=>
        L.derive(h.root,L.ruleFor(file,port,h.condition))===value);
    });
    for (const i of new Set(opened)) {
      const w=file.witnesses?.[i];
      if (!w) continue;
      add('w'+i,w.name,w.observed,'失物本名与补证',h=>{
        const old=w.family?h.root[0]+'an':h.root;
        return L.derive(old,L.ruleFor(file,w.port,h.condition))===w.observed;
      });
    }
    const target=cards.reduce((bits,c)=>bits&c.mask,full);
    const shortest=new Map([[full,0]]);
    for (const card of cards) {
      for (const [mask,size] of [...shortest]) {
        const next=mask&card.mask;
        if (size+1<(shortest.get(next)??Infinity)) shortest.set(next,size+1);
      }
    }
    return {hypotheses,full,cards,target,minimum:shortest.get(target)};
  }

  function assess(problem, ids) {
    const selected=problem.cards.filter(card=>ids.includes(card.id));
    const joint=cards=>cards.reduce((mask,c)=>mask&c.mask,problem.full);
    const alternatives=mask=>problem.hypotheses.filter((h,i)=>(mask&~problem.target)&(1<<i));
    const mask=joint(selected);
    const sufficient=mask===problem.target;
    const deletions=selected.map(card=>{
      const without=joint(selected.filter(other=>other!==card));
      return {card,alternatives:alternatives(without)};
    });
    return {selected,sufficient,minimum:problem.minimum,optimal:sufficient&&selected.length===problem.minimum,
      alternatives:alternatives(mask),deletions};
  }
  const api={build,assess};
  if(typeof module!=='undefined'&&module.exports) module.exports=api;
  else scope.LockerProof=api;
})(globalThis);
