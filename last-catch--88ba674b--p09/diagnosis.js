/* Make coaching claims only after replaying the proposed inputs. */
(function(root) {
  'use strict';
  const E=typeof module==='object'?require('./engine.js'):root.Trapeze;
  function armEdit(windows,index,start,end) {
    const copy=windows.filter((_,i)=>i!==index).map(w=>[...w]);
    copy.push([start,end]);copy.sort((a,b)=>a[0]-b[0]);
    if(copy.some(([a,b],i)=>a>=b || (i && a-copy[i-1][1]<E.REST)))return null;
    return copy;
  }
  function diagnose(act,windows,drops,state) {
    if(state.status!=='miss')return null;
    const n=state.leg,leg=act.legs[n], prior=state.marks.at(-1)?.tick||0;
    const oldDrop=state.launch?.tick??null;
    const armCue=leg.assist?leg.release:Math.floor(leg.catch/E.BEAT)*E.BEAT;
    const indices=windows.map((w,i)=>({i,start:w[0]})).filter(w=>w.start>=prior)
      .sort((x,y)=>Math.abs(x.start-armCue)-Math.abs(y.start-armCue)).map(w=>w.i);
    const succeeds=(w,d)=>E.perform(act,w,d).marks.length>n;
    function flyer(at) {
      if(at<prior||at>=act.end)return null;
      const d=drops.filter(t=>t!==oldDrop);
      if(d.includes(at))return null;
      return {role:'flyer',from:oldDrop,to:at,windows,drops:[...d,at].sort((a,b)=>a-b)};
    }
    function catcher(at) {
      if(leg.to==='platform'||at<prior||at>=act.end)return [];
      // Also try inserting a missing cue without removing an earlier valid one.
      return [...indices,-1].map(i=>{
        const w=armEdit(windows,i,at,Math.min(act.end,at+E.MAX_REACH));
        return w && {role:'catcher',from:i<0?null:windows[i][0],to:at,windows:w,drops};
      }).filter(Boolean);
    }
    const armFirst=state.reason.includes('臂');
    const shifts=[0,-E.BEAT,E.BEAT,-2*E.BEAT,2*E.BEAT];
    for(const shift of shifts){
      const f=flyer(leg.release+shift),c=catcher(armCue+shift);
      const choices=armFirst?[...c,f]:[f,...c];
      for(const fix of choices)if(fix && succeeds(fix.windows,fix.drops))return {kind:'single',leg:n,fix};
    }
    const f=flyer(leg.release);
    if(f)for(const c of catcher(armCue)){
      if(succeeds(c.windows,f.drops))return {kind:'pair',leg:n,fixes:[c,f]};
    }
    return {kind:'unknown',leg:n};
  }
  const api={diagnose};
  if(typeof module==='object')module.exports=api;else root.TrapezeCoach=api;
})(globalThis);
