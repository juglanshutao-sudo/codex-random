/* One mutable route per chamber, plus independent records per winning length.
   Separate keys keep different rooms and different best lengths race-free. */
(function(root) {
  'use strict';
  function create(rooms, engine) {
    const prefix='amber-vault.cabinet.v2.', legacyKey='amber-vault.cabinet.v1';
    const source=()=>window.localStorage;
    const memory=rooms.map(()=>({run:'',best:null,unsaved:false}));
    let available=true, legacy={};
    function playback(room,tape) {
      const states=[engine.initial(room)];
      if(typeof tape!=='string'||tape.length>room.limit)return states;
      for(const action of tape) {
        const next=engine.step(room,states.at(-1),action);
        if(next===states.at(-1))break;
        states.push(next);
      }
      return states;
    }
    function valid(i,tape,win=false) {
      if(typeof tape!=='string'||tape.length>rooms[i].limit)return false;
      const states=playback(rooms[i],tape);
      return states.length===tape.length+1 && (!win || states.at(-1).status==='won');
    }
    try {legacy=JSON.parse(source().getItem(legacyKey))||{};}catch{}
    function refresh(i) {
      const m=memory[i];
      try {
        const db=source();
        const run=db.getItem(prefix+'run.'+i)??legacy.runs?.[i];
        if(!m.unsaved && valid(i,run))m.run=run;
        const old=legacy.bests?.[i];
        if(valid(i,old,true)&&(!m.best||old.length<m.best.length))m.best=old;
        const limit=m.best?m.best.length-1:rooms[i].limit;
        for(let length=1;length<=limit;length++){
          const tape=db.getItem(prefix+'best.'+i+'.'+length);
          if(tape?.length===length && valid(i,tape,true)){m.best=tape;break;}
        }
      }catch{available=false;}
      return m;
    }
    function writeRun(i,tape,won) {
      const m=memory[i];m.run=tape;
      if(won && (!m.best||tape.length<m.best.length))m.best=tape;
      try{
        const db=source();
        if(won)db.setItem(prefix+'best.'+i+'.'+tape.length,tape);
        db.setItem(prefix+'run.'+i,tape);m.unsaved=false;available=true;
      }catch{m.unsaved=true;available=false;}
    }
    function selected() {
      try{
        const raw=sessionStorage.getItem(prefix+'selected')??source().getItem(prefix+'selected')??legacy.selected;
        const i=Number(raw);return Number.isInteger(i)&&rooms[i]?i:0;
      }catch{return 0;}
    }
    function select(i) {
      try {
        sessionStorage.setItem(prefix+'selected',String(i));
        source().setItem(prefix+'selected',String(i));
      }catch{available=false;}
    }
    return {refresh,writeRun,playback,selected,select,memory,prefix,get available(){return available;}};
  }
  root.VaultStorage={create};
})(globalThis);
