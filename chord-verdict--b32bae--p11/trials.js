'use strict';
(function(root) {
  const engine=typeof module!=='undefined' && module.exports?require('./engine.js'):root.Chord;
  const kindName={capture:'键区录入',virtual:'虚拟样本',edited:'编辑输入',imported:'导入输入'};
  function cleanSession(session) {
    const v=engine.validate(session);
    return {term:v.term,mode:v.mode,rules:v.rules.map(r=>({keys:[...r.keys],action:r.action})),
      events:v.events.map(({t,key,edge})=>({t,key,edge}))};
  }
  function sameEdge(a,b) {
    return a && b && a.key===b.key && a.edge===b.edge && a.kind===b.kind;
  }
  function firstDifference(a,b) {
    let timing=null;
    for(let i=0;i<Math.max(a.length,b.length);i++) {
      if(!sameEdge(a[i],b[i]))return {index:i,what:'event',a:a[i]||null,b:b[i]||null};
      if(timing===null && a[i].t!==b[i].t)timing={index:i,what:'time',a:a[i],b:b[i]};
    }
    return timing;
  }
  function relative(edges,origin) { return edges.map(e=>({...e,t:e.t-origin})); }
  function compare(base,current) {
    const left=base.events[0].t,right=current.events[0].t;
    const mixed={...current,events:base.events};
    const original=relative(engine.simulate(base,false).output,left);
    const replay=relative(engine.simulate(mixed,false).output,left);
    const latest=relative(engine.simulate(current,false).output,right);
    const inputs=firstDifference(relative(base.events,left),relative(current.events,right));
    return {original,replay,latest,inputs,ruleEffect:firstDifference(original,replay),inputEffect:firstDifference(replay,latest)};
  }
  const api={cleanSession,kindName,compare};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Trials=api;
})(globalThis);
