(function () {
  'use strict';
  const commonJS = typeof module !== 'undefined' && module.exports;
  const weave = commonJS ? require('./weave.js') : window.Weave;
  const repair = commonJS ? require('./repair-engine.js') : window.Repair;
  const prefix = 'selvedge-studio.repair.v1.';
  const dailyWindow = 31;
  const dayMs = 86400000;

  function localDateKey() {
    const now = new Date();
    return [now.getFullYear(), String(now.getMonth() + 1).padStart(2, '0'),
      String(now.getDate()).padStart(2, '0')].join('-');
  }

  function copyMission(mission) {
    return {...mission, allowed: [...mission.allowed],
      target: weave.cloneDraft(mission.target), broken: weave.cloneDraft(mission.broken)};
  }

  function allowedDraft(draft, mission) {
    if (!weave.validDraft(draft)) return false;
    return Object.keys(mission.broken).every(key => mission.allowed.includes(key) ||
      JSON.stringify(mission.broken[key]) === JSON.stringify(draft[key]));
  }

  function create(storage) {
    if (storage === undefined) {
      try { storage = globalThis.localStorage; } catch { storage = null; }
    }
    let storageOK = Boolean(storage);
    const pending = new Map();
    const markers = new Map();
    const progress = new Map();
    const fixed = new Map(repair.missions.map(mission => [mission.id, mission]));
    let today = localDateKey();
    let daily = repair.daily(today);

    function read(key) {
      if (pending.has(key)) return pending.get(key);
      if (!storage) return null;
      let text;
      try { text = storage.getItem(prefix + key); } catch { storageOK = false; return null; }
      try { return JSON.parse(text); } catch { return null; }
    }

    function write(key, value) {
      if (!storage) return;
      pending.set(key, value);
      for (const [entry, data] of pending) {
        try {
          storage.setItem(prefix + entry, JSON.stringify(data));
          pending.delete(entry);
        } catch { /* Keep the pending value available until the next write. */ }
      }
      storageOK = pending.size === 0;
    }

    const prefs = read('view');
    let mode = prefs?.mode === 'free' ? 'free' : 'repair';
    let selection = prefs?.selection === 'daily' || fixed.has(prefs?.selection)
      ? prefs.selection : repair.missions[0].id;

    function currentMission() {
      const date = localDateKey();
      if (date !== today) {
        progress.delete(daily.id);
        daily = repair.daily(date);
        today = date;
      }
      return selection === 'daily' ? daily : fixed.get(selection);
    }

    // A daily completion occupies one of 31 rotating slots; reading a slot
    // also checks its full date, so an older year's stamp cannot count today.
    function stampKey(id) {
      if (fixed.has(id)) return 'done.' + id;
      const serial = Date.parse(id.slice(6) + 'T00:00:00Z') / dayMs;
      return 'done.day.' + ((serial % dailyWindow + dailyWindow) % dailyWindow);
    }

    function recordCompletion(draft, mission) {
      const result = repair.score(draft, mission.target);
      if (result.matches !== 64 || result.total !== 64) return;
      const key = stampKey(mission.id);
      if (markers.get(key) === mission.id) return;
      markers.set(key, mission.id);
      write(key, mission.id);
    }

    function session(mission) {
      if (!progress.has(mission.id)) {
        const restored = read('draft.' + selection);
        const valid = restored?.id === mission.id && allowedDraft(restored.draft, mission);
        const draft = weave.cloneDraft(valid ? restored.draft : mission.broken);
        progress.set(mission.id, {draft, past: [], future: []});
        if (valid) recordCompletion(draft, mission);
      }
      return progress.get(mission.id);
    }

    function commit(entry, next, mission) {
      entry.draft = next;
      write('draft.' + selection, {id: mission.id, draft: next});
      recordCompletion(next, mission);
      return true;
    }

    function move(source, destination) {
      if (mode !== 'repair') return false;
      const mission = currentMission();
      const entry = session(mission);
      if (!entry[source].length) return false;
      entry[destination].push(entry.draft);
      return commit(entry, entry[source].pop(), mission);
    }

    function edit(draft) {
      if (mode !== 'repair') return false;
      const mission = currentMission();
      if (!allowedDraft(draft, mission)) return false;
      const entry = session(mission);
      const next = weave.cloneDraft(draft);
      if (JSON.stringify(entry.draft) === JSON.stringify(next)) return false;
      entry.past.push(entry.draft);
      if (entry.past.length > 64) entry.past.shift();
      entry.future.length = 0;
      return commit(entry, next, mission);
    }

    return {
      get mode() { return mode; },
      setMode(value) {
        if ((value !== 'repair' && value !== 'free') || value === mode) return false;
        mode = value;
        write('view', {selection, mode});
        return true;
      },
      get mission() { return copyMission(currentMission()); },
      select(id) {
        currentMission();
        const key = id === daily.id ? 'daily' : id;
        if (key !== 'daily' && !fixed.has(key)) return false;
        if (selection === key && mode === 'repair') return false;
        selection = key;
        mode = 'repair';
        write('view', {selection, mode});
        return true;
      },
      get daily() { currentMission(); return copyMission(daily); },
      get draft() { return weave.cloneDraft(session(currentMission()).draft); },
      get completed() {
        currentMission();
        const todayMs = Date.parse(today + 'T00:00:00Z');
        const ids = [...fixed.keys()];
        for (let daysAgo = 0; daysAgo < dailyWindow; daysAgo++) {
          const date = new Date(todayMs - dayMs * daysAgo).toISOString().slice(0, 10);
          ids.push('daily-' + date);
        }
        return ids.filter(id => {
          const key = stampKey(id);
          return markers.get(key) === id || read(key) === id;
        });
      },
      get canUndo() { return mode === 'repair' && session(currentMission()).past.length > 0; },
      get canRedo() { return mode === 'repair' && session(currentMission()).future.length > 0; },
      get storageOK() { return storageOK; },
      edit,
      undo() { return move('past', 'future'); },
      redo() { return move('future', 'past'); },
      reset() { return edit(currentMission().broken); },
    };
  }

  const api = {create};
  if (commonJS) module.exports = api;
  if (typeof window !== 'undefined') window.RepairState = api;
})();
