const Notebook = (() => {
  const memory = new Map();
  const storageKey = plan => 'protocol-notebook:v1:' + plan.id;

  function initial(plan) {
    return { grid: plan.initial.map(row => row.slice()), undo: [], row: 0, missing: 0 };
  }

  function validGrid(plan, grid) {
    if (!Array.isArray(grid) || grid.length !== plan.initial.length) return false;
    for (let i = 0; i < grid.length; i++) {
      const row = grid[i];
      const original = plan.initial[i];
      if (!Array.isArray(row) || row.length !== original.length) return false;
      const counts = [0, 0, 0];
      for (let j = 0; j < row.length; j++) {
        const value = row[j];
        if (value !== -1 && value !== 0 && value !== 1) return false;
        counts[original[j] + 1]++;
        counts[value + 1]--;
      }
      if (counts.some(count => count !== 0)) return false;
    }
    return true;
  }

  function record(plan, state) {
    if (!state || !validGrid(plan, state.grid) || !Array.isArray(state.undo)) return null;
    const rows = state.grid.length;
    if (!Number.isInteger(state.row) || state.row < 0 || state.row >= rows ||
        !Number.isInteger(state.missing) || state.missing < -1 || state.missing >= rows) return null;
    const undo = state.undo.filter(grid => validGrid(plan, grid)).slice(-50);
    return { grid: state.grid, undo, row: state.row, missing: state.missing };
  }

  function read(plan) {
    const key = storageKey(plan);
    const cached = memory.get(key);
    let text = cached?.text;
    if (!cached?.memoryOnly) {
      try {
        text = localStorage.getItem(key);
      } catch {
        // Keep the last snapshot if persistent storage is inaccessible.
      }
    }
    if (text != null) {
      try {
        const state = record(plan, JSON.parse(text));
        if (state) {
          memory.set(key, { text, memoryOnly: cached?.memoryOnly === true });
          return state;
        }
      } catch {
        // An interrupted or incompatible record starts a fresh notebook.
      }
      try {
        localStorage.removeItem(key);
      } catch {}
    }
    memory.delete(key);
    return initial(plan);
  }

  function save(plan, state) {
    const checked = record(plan, state);
    if (!checked) return false;
    const key = storageKey(plan);
    const text = JSON.stringify(checked);
    let memoryOnly = false;
    try {
      localStorage.setItem(key, text);
    } catch {
      memoryOnly = true;
    }
    memory.set(key, { text, memoryOnly });
    return true;
  }

  return { read, save, initial };
})();
