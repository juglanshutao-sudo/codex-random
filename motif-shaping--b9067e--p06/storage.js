'use strict';

// One readwrite transaction owns each revision check and its replacement.
const Papers = (() => {
  const legacyKey = 'motif-shaping:pattern:1';
  const sessionKey = 'motif-shaping:opened:2';
  let database;

  function request(req) {
    return new Promise((resolve, reject) => {
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  async function connect() {
    if (!database) {
      const open = indexedDB.open('motif-shaping:workbook', 1);
      open.onupgradeneeded = () => {
        open.result.createObjectStore('papers', {keyPath:'id'});
        open.result.createObjectStore('preferences');
      };
      database = request(open).then(db => {
        db.onversionchange = () => { db.close(); database = undefined; };
        return db;
      }).catch(error => { database = undefined; throw error; });
    }
    return database;
  }
  async function transaction(mode, work) {
    const db = await connect();
    const tx = db.transaction(['papers','preferences'], mode);
    const complete = new Promise((resolve,reject) => {
      tx.oncomplete = resolve;
      tx.onabort = () => reject(tx.error || Error('写入已取消'));
    });
    try {
      const value = await work(tx.objectStore('papers'), tx.objectStore('preferences'));
      await complete;
      return value;
    } catch (error) {
      try { tx.abort(); } catch { /* May have already aborted. */ }
      await complete.catch(() => {});
      throw error;
    }
  }
  function remember(id) {
    try { sessionStorage.setItem(sessionKey,id); } catch { /* Global last-open still works. */ }
  }
  async function resume() {
    let tabId;
    try { tabId = sessionStorage.getItem(sessionKey); } catch { /* Use global last-open. */ }
    const record=await transaction('readwrite', async (papers,prefs) => {
      if (!await request(prefs.get('initialized'))) {
        let text;
        try { text=localStorage.getItem(legacyKey); } catch { /* Legacy storage is optional. */ }
        if (text) {
          const old=JSON.parse(text);
          if (old.kind!=='motif-workpaper' || old.version!==1 || !Array.isArray(old.done)) throw Error('旧档格式有误');
          const row=Shaper.plan(old.config);
          const done=[...new Set(old.done.filter(i=>Number.isInteger(i) && i>=0 && i<row.steps.length))];
          await request(papers.add({id:'legacy-v1',revision:1,config:row.config,done,updated:Date.now()}));
          await request(prefs.put('legacy-v1','last'));
        }
        await request(prefs.put(true,'initialized'));
      }
      if (tabId) {
        const own=await request(papers.get(tabId));
        if (own) return own;
      }
      const last=await request(prefs.get('last'));
      return last ? request(papers.get(last)) : null;
    });
    if (record) remember(record.id);
    return record;
  }
  function identity() {
    const bits=crypto.getRandomValues(new Uint8Array(16));
    return Array.from(bits,b=>b.toString(16).padStart(2,'0')).join('');
  }
  async function save(owner,config,done,{activate=false}={}) {
    const record=await transaction('readwrite',async (papers,prefs) => {
      let revision=1;
      if (owner) {
        const current=await request(papers.get(owner.id));
        if (!current || current.revision!==owner.revision) {
          const error=Error('此纸样已有更新');
          error.name='WorksheetConflict';
          throw error;
        }
        revision=current.revision+1;
      }
      const next={id:owner?.id || identity(),revision,config,done:[...done].sort((a,b)=>a-b),updated:Date.now()};
      if (owner) await request(papers.put(next));
      else await request(papers.add(next));
      if (activate) {
        await request(prefs.put(next.id,'last'));
        await request(prefs.put(true,'initialized'));
      }
      return next;
    });
    if (activate) remember(record.id);
    return record;
  }
  async function open(id) {
    const record=await transaction('readwrite',async (papers,prefs) => {
      const paper=await request(papers.get(id));
      if (!paper) throw Error('纸样无法读取');
      await request(prefs.put(id,'last'));
      return paper;
    });
    remember(id);
    return record;
  }
  function list() {
    return transaction('readonly',async papers => {
      const all=await request(papers.getAll());
      return all.sort((a,b)=>b.updated-a.updated || a.id.localeCompare(b.id));
    });
  }
  return {resume,save,open,list};
})();
