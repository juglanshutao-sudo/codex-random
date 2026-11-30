(function () {
  'use strict';
  const weave = typeof module !== 'undefined' && module.exports ? require('./weave.js') : window.Weave;
  const currentKey = 'selvedge-studio.v1.current';
  const savedPrefix = 'selvedge-studio.v1.swatch.';
  const historyLimit = 64;
  const libraryLimit = 60;

  function readJson(text) {
    try { return JSON.parse(text); }
    catch { return null; }
  }

  function validName(value) {
    return typeof value === 'string' && value.trim() !== '' && Array.from(value.trim()).length <= 48;
  }

  function create(storage) {
    if (storage === undefined) {
      try { storage = globalThis.localStorage; }
      catch { storage = null; }
    }
    let storageOK = Boolean(storage);
    let draft = weave.cloneDraft(weave.presets[0]);
    let records = new Map();
    const pending = new Map();
    const past = [];
    const future = [];

    if (storage) {
      try {
        const restored = readJson(storage.getItem(currentKey));
        if (weave.validDraft(restored)) draft = weave.cloneDraft(restored);
      } catch { storageOK = false; }
    }

    // Each swatch has its own key so that another tab can add or delete a
    // different swatch without replacing this tab's collection.
    function refreshRecords() {
      if (!storage || pending.size) return;
      const fresh = new Map();
      try {
        for (let i = 0; i < storage.length; i++) {
          const key = storage.key(i);
          if (!key || !key.startsWith(savedPrefix)) continue;
          const record = readJson(storage.getItem(key));
          if (record && validName(record.name) && Number.isSafeInteger(record.time) &&
              weave.validDraft(record.draft)) fresh.set(key.slice(savedPrefix.length), record);
        }
        records = fresh;
      } catch { storageOK = false; }
    }
    refreshRecords();

    function persist(key, value) {
      if (!storage) return;
      pending.set(key, value);
      // Retry a failed save on the next operation. Deletions can free enough
      // quota to finish earlier writes without dropping the in-memory draft.
      const entries = Array.from(pending).sort((a, b) => Number(a[1] !== null) - Number(b[1] !== null));
      for (const [entryKey, entryValue] of entries) {
        try {
          if (entryValue === null) storage.removeItem(entryKey);
          else storage.setItem(entryKey, entryValue);
          pending.delete(entryKey);
        } catch { /* Pending entries still belong to this tab. */ }
      }
      storageOK = pending.size === 0;
    }

    function move(from, to) {
      if (!from.length) return false;
      to.push(draft);
      draft = from.pop();
      persist(currentKey, JSON.stringify(draft));
      return true;
    }

    return {
      get draft() { return weave.cloneDraft(draft); },
      get saved() {
        refreshRecords();
        return Array.from(records).sort((a, b) => b[1].time - a[1].time || b[0].localeCompare(a[0]))
          .map(([key, record]) => ({key, name: record.name, draft: weave.cloneDraft(record.draft)}));
      },
      get canUndo() { return past.length > 0; },
      get canRedo() { return future.length > 0; },
      get storageOK() { return storageOK; },
      edit(nextDraft) {
        if (!weave.validDraft(nextDraft)) return false;
        const next = weave.cloneDraft(nextDraft);
        const encoded = JSON.stringify(next);
        if (encoded === JSON.stringify(draft)) return false;
        past.push(draft);
        if (past.length > historyLimit) past.shift();
        future.length = 0;
        draft = next;
        persist(currentKey, encoded);
        return true;
      },
      undo() { return move(past, future); },
      redo() { return move(future, past); },
      save(name) {
        refreshRecords();
        if (!validName(name) || records.size >= libraryLimit) return false;
        const time = Math.max(Date.now(), ...Array.from(records.values(), record => record.time + 1));
        const key = globalThis.crypto?.randomUUID?.() ?? time.toString(36) + '-' + Math.random().toString(36).slice(2);
        const record = {name: name.trim(), time, draft: weave.cloneDraft(draft)};
        records.set(key, record);
        persist(savedPrefix + key, JSON.stringify(record));
        return key;
      },
      remove(key) {
        refreshRecords();
        if (!records.delete(key)) return false;
        persist(savedPrefix + key, null);
        return true;
      },
    };
  }

  const api = {create};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof window !== 'undefined') window.StudioState = api;
})();
