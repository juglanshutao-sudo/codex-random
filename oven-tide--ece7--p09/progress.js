/* Stored values use the original {v, id, paths} shape. Callers provide a shift
   and the action sequence they actually saw before confirming a change. */
const OvenProgress = (() => {
  const legacyKey = "oven-tide.records.v1";
  const storeName = "progress";
  const recordKey = "current";

  function validate(record) {
    if (record?.v !== 1 || !Number.isInteger(record.id) || !Oven.shifts[record.id] ||
        !Array.isArray(record.paths) || record.paths.length !== Oven.shifts.length) {
      throw Error("无效的炉班存档");
    }
    record.paths.forEach((actions, shift) => Oven.replay(shift, actions));
    return record;
  }

  function readLegacy() {
    const raw = localStorage.getItem(legacyKey);
    if (raw === null) return {v: 1, id: 0, paths: Oven.shifts.map(() => [])};
    return validate(JSON.parse(raw));
  }

  function open() {
    return new Promise((resolve, reject) => {
      const request = indexedDB.open("oven-tide.saves", 1);
      request.onupgradeneeded = () => request.result.createObjectStore(storeName);
      request.onerror = () => reject(request.error);
      let abandoned = false;
      request.onblocked = () => {
        abandoned = true;
        reject(Error("存档数据库被旧连接占用"));
      };
      request.onsuccess = () => {
        const db = request.result;
        if (abandoned) { db.close(); return; }
        db.onversionchange = () => db.close();
        resolve(db);
      };
    });
  }

  function edit(record, {shift, expected, actions}) {
    if (JSON.stringify(record.paths[shift]) !== JSON.stringify(expected)) {
      return {record, changed: false};
    }
    const paths = record.paths.slice();
    paths[shift] = actions;
    return {record: {v: 1, id: shift, paths}, changed: true};
  }

  function transact(db, change) {
    return new Promise((resolve, reject) => {
      const tx = db.transaction(storeName, change ? "readwrite" : "readonly");
      const store = tx.objectStore(storeName);
      const request = store.get(recordKey);
      let outcome;
      tx.oncomplete = () => resolve(outcome);
      tx.onabort = () => reject(tx.error || Error("存档事务中止"));
      request.onsuccess = () => {
        try {
          const record = request.result === undefined ? readLegacy() : validate(request.result);
          outcome = change ? edit(record, change) : {record, changed: false};
          if (outcome.changed) store.put(outcome.record, recordKey);
        } catch (error) {
          tx.abort();
          reject(error);
        }
      };
    });
  }

  async function write(db, change) {
    async function commit() {
      const result = await transact(db, change);
      if (result.changed) {
        try {
          localStorage.setItem(legacyKey, JSON.stringify(result.record));
        } catch {
          result.mirrorFailed = true;
        }
      }
      return result;
    }
    // Only the compatibility copy lives outside IndexedDB. Cooperating tabs
    // with Web Locks also serialize publishing that copy after a successful commit.
    return navigator.locks ? navigator.locks.request(legacyKey, commit) : commit();
  }
  return {open, readLegacy, edit, read: db => transact(db), write};
})();
