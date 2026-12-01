/* A key for each complete line avoids a read/modify/write race between tabs. */
const TideStore = (() => {
  const latest = 'countermarch.tideline.session.v1';
  const tab = latest + '.active';
  const prefix = latest + '.line.';
  function lines() {
    const saved = [];
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (!key?.startsWith(prefix)) continue;
      const code = key.slice(prefix.length);
      try {
        const parsed = Tide.decode(code);
        saved.push({code, parsed, time:Number(localStorage.getItem(key))});
      } catch { /* Ignore damaged entries, preserving all other lines. */ }
    }
    return saved.sort((a,b) => b.time - a.time || a.code.localeCompare(b.code));
  }
  function archive(code) {
    localStorage.setItem(prefix + code, String(Date.now()));
  }
  function save(code, parent) {
    archive(code);
    localStorage.setItem(latest, code);
    sessionStorage.setItem(tab, code);
    // The new child contains all of its parent's moves. Sibling keys are never removed.
    if (parent && parent !== code) localStorage.removeItem(prefix + parent);
  }
  function load() {
    const recent = localStorage.getItem(latest);
    if (recent && !lines().length) {
      try { Tide.decode(recent); archive(recent); } catch { /* Try other sources. */ }
    }
    for (const code of [sessionStorage.getItem(tab), recent]) {
      if (!code) continue;
      try {
        const game = Tide.decode(code);
        sessionStorage.setItem(tab, code);
        return game;
      } catch { /* Try the next saved line. */ }
    }
    const fallback = lines()[0];
    if (fallback) sessionStorage.setItem(tab, fallback.code);
    return fallback?.parsed;
  }
  return {save,load,lines,archive,changed:key=>!key || key.startsWith(prefix)};
})();
