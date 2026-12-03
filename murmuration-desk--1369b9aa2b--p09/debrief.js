/* Reconstruct from moves alone, so the exported account and the replay can
   also be checked by running the ordinary flight rule independently. */
(function(host){
  const model=typeof module!=='undefined' && module.exports?require('./flock.js'):host.Flock;
  function frames(level,actions){
    const history=[model.begin(level)];
    for(const a of actions)history.push(model.flight(level,history.at(-1),a));
    return history;
  }
  function gateResult(gate,history){
    const approach=history[gate.at-1].birds.filter(b=>!b.roost);
    const above=[],below=[];let landed=0;
    for(const b of approach){
      const h=history[gate.at].birds[b.id].y;
      if(h<gate.min)above.push(gate.min-h);
      else if(h>gate.max)below.push(h-gate.max);
      else landed++;
    }
    return {...gate,landed,above,below};
  }
  function alternate(level,actions,actual){
    const allHome=actual===level.birds.length;
    // Prefer the fewest changed decisions that improve the real result.
    // On a perfect route look for a single action on which that finish depended.
    for(const edits of [1,2]){
      let best=null;
      function tryFrom(i,changed,path,used){
        if(used>level.flags)return;
        if(i===actions.length){
          if(changed!==edits)return;
          const score=model.count(model.run(level,path));
          const gain=allHome?actual-score:score-actual;
          if(gain>0 && (!best || gain>best.gain))best={actions:path,score,gain};
          return;
        }
        for(const a of [0,1,2,3]){
          const n=changed+Number(a!==actions[i]);
          if(n<=edits && n+actions.length-i-1>=edits)tryFrom(i+1,n,[...path,a],used+Number(a!==0));
        }
      }
      tryFrom(0,0,[],0);
      if(best){
        best.changed=actions.map((a,i)=>({turn:i+1,from:a,to:best.actions[i]})).filter(d=>d.from!==d.to);
        return best;
      }
    }
    return null;
  }
  function report(level,actions){
    const history=frames(level,actions),score=model.count(history.at(-1));
    const gates=level.gates.filter(g=>g.at<history.length).map(g=>gateResult(g,history));
    const alternative=actions.length===level.winds.length?alternate(level,actions,score):null;
    return {history,score,gates,alternative};
  }
  const api={frames,gateResult,report};
  if(typeof module!=='undefined' && module.exports)module.exports=api;else host.Debrief=api;
})(globalThis);
