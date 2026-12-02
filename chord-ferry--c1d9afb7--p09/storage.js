(function(scope) {
  "use strict";
  const root="chord-ferry.save.v2.", active=root+"current";
  function read(key) {
    const value=localStorage.getItem(key);
    try { return JSON.parse(value); } catch { return null; }
  }
  function validPath(route,path) {
    if (!Array.isArray(path)||path.length>route.stops.length) return null;
    const candidate=Ferry.state(route,path);
    return candidate.path.length===path.length ? candidate : null;
  }
  function remember(id,route,path) {
    const result=validPath(route,path);
    if(result?.done) {
      // Different scores use different keys, so racing completions cannot erase a lower score.
      localStorage.setItem(root+id+".best."+result.used,JSON.stringify(result.path));
    }
  }
  function load(routes) {
    const game=Ferry.validSave(routes,read("chord-ferry.save.v1"));
    for (const [id,route] of routes.entries()) {
      const checkpoint=validPath(route,read(root+id+".path"));
      if(checkpoint) game.paths[id]=checkpoint.path;
      let best=validPath(route,game.records[id]);
      if(checkpoint?.done && (!best || checkpoint.used<best.used)) best=checkpoint;
      // The finite travel budget bounds the number of possible score keys.
      for (let score=0;score<(best?.used??(route.budget+1));score++) {
        const witness=validPath(route,read(root+id+".best."+score));
        if(witness?.done && witness.used===score) {best=witness;break;}
      }
      if(best) game.records[id]=best.path;
    }
    let selected=localStorage.getItem(active);
    try { selected=sessionStorage.getItem(active)??selected; } catch {}
    if (selected!==null && routes[Number(selected)]) game.current=Number(selected);
    return game;
  }
  function move(id,route,path,record) {
    // Write the immutable score witness first; resuming an old tab may change the checkpoint only.
    remember(id,route,record);
    if(record!==path) remember(id,route,path);
    localStorage.setItem(root+id+".path",JSON.stringify(path));
  }
  function select(id) {
    localStorage.setItem(active,String(id));
    try { sessionStorage.setItem(active,String(id)); } catch {}
  }
  scope.FerryStorage={load,move,select};
})(globalThis);
