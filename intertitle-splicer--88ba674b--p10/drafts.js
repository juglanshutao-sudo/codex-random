'use strict';
// Each editor owns one atomic localStorage key per card. Its vector records
// exactly which heads it has seen. Concurrent heads are independently durable.
const DraftShelf = (() => {
  const prefix='intertitle-splicer/card/3/';
  const path=(film,slot)=>prefix+film+'/'+slot+'/';
  const covers=(a,b)=>Object.entries(b).every(([id,n])=>(a[id]||0)>=n);
  const merge=clocks=>{
    const result={};
    for(const clock of clocks)for(const [id,n] of Object.entries(clock))result[id]=Math.max(result[id]||0,n);
    return result;
  };
  function create(storage,writer){
    function heads(film,slot){
      const stem=path(film,slot),versions=[];
      for(let i=0;i<storage.length;i++){
        const key=storage.key(i);
        if(!key?.startsWith(stem))continue;
        try {
          const branch=JSON.parse(storage.getItem(key)),owner=key.slice(stem.length);
          if(!branch?.entry||!branch.clock||!Object.hasOwn(branch.clock,owner)||
              !Object.values(branch.clock).every(n=>Number.isSafeInteger(n)&&n>0))continue;
          versions.push({...branch,owner});
        }catch{ /* A malformed branch cannot invalidate another card or writer. */ }
      }
      return versions.filter(v=>!versions.some(w=>w!==v&&covers(w.clock,v.clock)&&!covers(v.clock,w.clock)))
        .sort((a,b)=>a.owner.localeCompare(b.owner));
    }
    function write(film,slot,entry,seen){
      const key=path(film,slot)+writer;
      const clock={...seen,[writer]:(seen[writer]||0)+1};
      storage.setItem(key,JSON.stringify({clock,entry}));return clock;
    }
    return {heads,write};
  }
  return {create,covers,merge,prefix};
})();
