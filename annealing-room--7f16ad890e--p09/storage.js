"use strict";
// A read/write transaction serializes competing work on an order. A stale
// decision never silently advances a turn or resets somebody else's route.
const Archive = (() => {
  const legacyKey = "annealing-room-7f16ad890e-v1";
  const preferenceKey = "annealing-room-7f16ad890e-view";
  const databaseName = "annealing-room-7f16ad890e";
  const validIndex = i => Number.isInteger(i) && i >= 0 && i < orders.length;
  const empty = () => orders.map((_,i)=>({id:i,rev:0,run:[],won:false}));
  let db, memory = empty();
  function notice(message) { document.getElementById("notice").textContent = message; }
  function legacy() {
    const rows = empty();
    try {
      const v = JSON.parse(localStorage.getItem(legacyKey));
      if (v === null) return {order:0, choice:0, rows};
      if (!validIndex(v.order) || ![0,1,2].includes(v.choice) ||
          !Array.isArray(v.runs) || v.runs.length !== rows.length ||
          !Array.isArray(v.wins) || v.wins.length !== rows.length) throw Error();
      for (const row of rows) {
        const run=v.runs[row.id], won=v.wins[row.id];
        if (!Array.isArray(run) || run.length>orders[row.id].wind.length || typeof won!=="boolean") throw Error();
        Kiln.replay(orders[row.id],run);
        row.run=run; row.won=won;
      }
      return {order:v.order, choice:v.choice, rows};
    } catch {
      notice("未能读取旧存档，已使用可用的工单记录。");
      return {order:0, choice:0, rows:empty()};
    }
  }
  function preference(defaults) {
    try {
      const p=JSON.parse(sessionStorage.getItem(preferenceKey) || localStorage.getItem(preferenceKey));
      if (p && validIndex(p.order) && [0,1,2].includes(p.choice)) return p;
    } catch {}
    return {order:defaults.order, choice:defaults.choice};
  }
  function remember(order, choice) {
    try {
      sessionStorage.setItem(preferenceKey,JSON.stringify({order,choice}));
      localStorage.setItem(preferenceKey,JSON.stringify({order,choice:0}));
    } catch {}
  }
  async function open() {
    const old=legacy();
    memory=old.rows;
    try {
      db=await new Promise((resolve,reject)=>{
        const request=indexedDB.open(databaseName,1);
        request.onupgradeneeded=()=>{
          const store=request.result.createObjectStore("orders",{keyPath:"id"});
          old.rows.forEach(row=>store.put(row));
        };
        request.onsuccess=()=>resolve(request.result);
        request.onerror=()=>reject(request.error);
      });
      db.onversionchange=()=>db.close();
      await readAll();
    } catch {
      db=undefined;
      notice("本机无法打开存档，本标签页可继续游玩。");
    }
    return {...preference(old),rows:memory.slice()};
  }
  async function readAll() {
    if (!db) return memory.slice();
    return new Promise((resolve,reject)=>{
      const tx=db.transaction("orders","readonly");
      const request=tx.objectStore("orders").getAll();
      tx.oncomplete=()=>{memory=request.result;resolve(memory.slice())};
      tx.onerror=()=>reject(tx.error);
      tx.onabort=()=>reject(tx.error);
    });
  }
  function bestRoute(row) {
    if (row.best) return row.best;
    // V1 and V2 retained a win flag even after undo/reset. Only a winning
    // route still present at migration can be recovered as a replay.
    if (row.won && Kiln.replay(orders[row.id],row.run).status === "won") return row.run;
    return null;
  }
  function commit(expected, run) {
    const id=expected.id;
    function replacement(row) {
      const won=Kiln.replay(orders[id],run).status==="won";
      let best=bestRoute(row);
      if (won && (!best || Kiln.boardsUsed(run)<Kiln.boardsUsed(best))) best=run;
      return {...row,rev:row.rev+1,run,won:row.won||won,best};
    }
    function compare(row) {
      return row.rev===expected.rev ? {ok:true,row:replacement(row)} : {ok:false,row};
    }
    if (!db) {
      const result=compare(memory[id]);memory[id]=result.row;
      return Promise.resolve(result);
    }
    return new Promise((resolve,reject)=>{
      const tx=db.transaction("orders","readwrite");
      const store=tx.objectStore("orders");
      const request=store.get(id);
      let result;
      request.onsuccess=()=>{
        result=compare(request.result);
        if(result.ok)store.put(result.row);
      };
      tx.oncomplete=()=>{memory[id]=result.row;resolve(result)};
      tx.onabort=()=>reject(tx.error);
      tx.onerror=()=>reject(tx.error);
    });
  }
  return {open,readAll,remember,commit,bestRoute};
})();
