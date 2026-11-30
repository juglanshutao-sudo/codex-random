(function (root) {
  'use strict';

  const STORAGE_KEY = 'paper-chime.library.v1';
  const DEFAULT_TITLE = '未题名纸带';
  const HISTORY_LIMIT = 100;
  const MAX_FILE_BYTES = 128 * 1024;
  const FILE_FIELDS = new Set(['format', 'version', 'title', 'steps', 'bpm', 'notes']);

  function validCell(step, pitch, steps) {
    return Number.isInteger(step) && step >= 0 && step < steps &&
      Number.isInteger(pitch) && pitch >= 0 && pitch < 15;
  }

  function tempo(value) {
    return Math.max(40, Math.min(180, Math.round(value)));
  }

  function compareNotes(a, b) {
    return a[0] - b[0] || a[1] - b[1];
  }

  function validateFile(data) {
    if (data?.format !== 'paper-chime') throw new Error('请选择纸带音乐盒导出的 JSON 曲谱。');
    if (data.version !== 1) throw new Error('暂不支持这个曲谱版本。');
    if (Object.keys(data).some(key => !FILE_FIELDS.has(key))) {
      throw new Error('此版本的曲谱包含无法识别的字段。');
    }
    if (typeof data.title !== 'string' || !data.title.trim() || [...data.title].length > 80) {
      throw new Error('曲名需要包含 1 至 80 个字符。');
    }
    if (data.steps !== 32 && data.steps !== 64) throw new Error('纸带长度必须是 32 步或 64 步。');
    if (!Number.isInteger(data.bpm) || data.bpm < 40 || data.bpm > 180) {
      throw new Error('演奏速度必须是 40 至 180 之间的整数。');
    }
    if (!Array.isArray(data.notes) || data.notes.length > data.steps * 15) {
      throw new Error('音符列表不完整或打孔数量超出纸带容量。');
    }
    const seen = new Set();
    for (const note of data.notes) {
      if (!Array.isArray(note) || note.length !== 2 || !validCell(note[0], note[1], data.steps)) {
        throw new Error('曲谱中有无效的打孔位置或音高。');
      }
      const cell = note[0] * 15 + note[1];
      if (seen.has(cell)) throw new Error('同一位置和音高有重复的打孔。');
      seen.add(cell);
    }
  }

  function serialize({ title, steps, bpm, notes }) {
    const data = { format: 'paper-chime', version: 1, title, steps, bpm, notes };
    validateFile(data);
    return JSON.stringify(data);
  }

  function parseFile(text) {
    if (typeof text !== 'string') throw new Error('请选择 JSON 曲谱文件。');
    if (text.length > MAX_FILE_BYTES || new TextEncoder().encode(text).length > MAX_FILE_BYTES) {
      throw new Error('曲谱文件超过 128 KB，请选择单张纸带文件。');
    }
    let data;
    try { data = JSON.parse(text.replace(/^\uFEFF/, '')); }
    catch { throw new Error('文件不是有效的 JSON 曲谱。'); }
    validateFile(data);
    return data;
  }

  function readScore(raw) {
    if (!raw || typeof raw.id !== 'string' || !raw.id.trim()) return null;
    const steps = raw.steps === 64 ? 64 : 32;
    const notes = new Map();
    if (Array.isArray(raw.notes)) {
      for (const note of raw.notes) {
        if (!Array.isArray(note) || !validCell(note[0], note[1], steps)) continue;
        const [step, pitch] = note;
        notes.set(step * 15 + pitch, Object.freeze([step, pitch]));
      }
    }
    return Object.freeze({
      id: raw.id,
      title: typeof raw.title === 'string' && raw.title.trim() || DEFAULT_TITLE,
      description: typeof raw.description === 'string' ? raw.description : '',
      bpm: Number.isFinite(raw.bpm) ? tempo(raw.bpm) : 92,
      steps,
      notes: Object.freeze([...notes.values()].sort(compareNotes)),
    });
  }

  function create(presets, storage) {
    const builtins = new Map();
    for (const raw of presets) {
      const score = readScore(raw);
      if (score) builtins.set(score.id, score);
    }
    const firstId = builtins.keys().next().value;
    if (!firstId) throw new TypeError('The library needs at least one preset.');

    let users = new Map();
    let selectedId = firstId;
    let storageOK = false;
    let lastSaved = null;
    const histories = new Map();
    // Failed writes stay in memory and are replayed over other tabs' saves on retry.
    const pending = new Map();

    function readLibrary(raw) {
      const scores = new Map();
      let data;
      try { data = JSON.parse(raw); } catch { /* Recover an unreadable library. */ }
      if (Array.isArray(data?.scores)) {
        for (const entry of data.scores) {
          const score = readScore(entry);
          if (score && !builtins.has(score.id)) scores.set(score.id, score);
        }
      }
      return { scores, selectedId: data?.selectedId };
    }

    try {
      if (storage === undefined) storage = root.localStorage;
      lastSaved = storage.getItem(STORAGE_KEY);
      const saved = readLibrary(lastSaved);
      users = saved.scores;
      if (builtins.has(saved.selectedId) || users.has(saved.selectedId)) selectedId = saved.selectedId;
      storageOK = true;
    } catch { /* Editing remains available if storage is disabled. */ }

    function forkConflict(score) {
      const taken = new Set([...users.values()].map(item => item.title));
      let title;
      let number = 1;
      do {
        const suffix = number === 1 ? '（冲突副本）' : '（冲突副本 ' + number + '）';
        title = [...score.title].slice(0, 80 - suffix.length).join('') + suffix;
        number++;
      } while (taken.has(title));
      return Object.freeze({ ...score, id: nextId(), title });
    }

    function mergeRemote(latest) {
      const base = readLibrary(lastSaved).scores;
      users = readLibrary(latest).scores;
      const changed = id => JSON.stringify(base.get(id)) !== JSON.stringify(users.get(id));
      for (const id of histories.keys()) {
        if (changed(id)) histories.delete(id);
      }
      for (const [id, local] of [...pending]) {
        if (changed(id)) {
          pending.delete(id);
          if (!local || JSON.stringify(local) === JSON.stringify(users.get(id))) continue;
          const copy = forkConflict(local);
          users.set(copy.id, copy);
          pending.set(copy.id, copy);
          if (selectedId === id) selectedId = copy.id;
        } else if (local) users.set(id, local);
        else users.delete(id);
      }
      // Pending changes now target this version, even if the next write fails.
      lastSaved = latest;
    }

    function persist() {
      try {
        const latest = storage.getItem(STORAGE_KEY);
        if (latest !== lastSaved) mergeRemote(latest);
        if (!users.has(selectedId) && !builtins.has(selectedId)) selectedId = firstId;
        const serialized = JSON.stringify({ selectedId, scores: [...users.values()] });
        storage.setItem(STORAGE_KEY, serialized);
        lastSaved = serialized;
        pending.clear();
        storageOK = true;
      } catch { storageOK = false; }
    }

    function nextId() {
      let id;
      do {
        const token = root.crypto?.randomUUID?.() ||
          Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
        id = 'user-' + token;
      } while (builtins.has(id) || users.has(id));
      return id;
    }

    function current() {
      return users.get(selectedId) || builtins.get(selectedId);
    }

    function saveScore(score) {
      selectedId = score.id;
      users.set(score.id, score);
      pending.set(score.id, score);
      persist();
    }

    function edit(changes) {
      let before = current();
      if (builtins.has(selectedId)) before = Object.freeze({ ...before, id: nextId() });
      let history = histories.get(before.id);
      if (!history) {
        history = { undo: [], redo: [] };
        histories.set(before.id, history);
      }
      history.undo.push(before);
      if (history.undo.length > HISTORY_LIMIT) history.undo.shift();
      history.redo.length = 0;
      saveScore(Object.freeze({ ...before, ...changes }));
      return true;
    }

    function restore(from, to) {
      const history = histories.get(selectedId);
      if (!history?.[from].length) return false;
      history[to].push(current());
      saveScore(history[from].pop());
      return true;
    }

    return {
      get score() { return current(); },
      get selectedId() { return selectedId; },
      get canUndo() { return Boolean(histories.get(selectedId)?.undo.length); },
      get canRedo() { return Boolean(histories.get(selectedId)?.redo.length); },
      get storageOK() { return storageOK; },

      list() { return [...users.values()].reverse(); },

      select(id) {
        if (id === selectedId || (!builtins.has(id) && !users.has(id))) return false;
        selectedId = id;
        persist();
        return selectedId === id;
      },

      newScore(title = DEFAULT_TITLE) {
        const score = readScore({ id: nextId(), title });
        saveScore(score);
        return selectedId;
      },

      importScore(text) {
        const data = parseFile(text);
        const score = readScore({ ...data, id: nextId() });
        saveScore(score);
        return selectedId;
      },

      toggle(step, pitch) {
        const { notes, steps } = current();
        if (!validCell(step, pitch, steps)) return false;
        const next = notes.slice();
        const index = next.findIndex(([s, p]) => s === step && p === pitch);
        if (index >= 0) next.splice(index, 1);
        else {
          next.push(Object.freeze([step, pitch]));
          next.sort(compareNotes);
        }
        return edit({ notes: Object.freeze(next) });
      },

      setTempo(value) {
        if (typeof value === 'string' && value.trim()) value = Number(value);
        if (!Number.isFinite(value)) return false;
        const bpm = tempo(value);
        return bpm !== current().bpm && edit({ bpm });
      },

      setLength(steps) {
        if ((steps !== 32 && steps !== 64) || steps === current().steps) return false;
        const notes = current().notes.filter(([step]) => step < steps);
        return edit({ steps, notes: Object.freeze(notes) });
      },

      rename(title) {
        if (typeof title !== 'string') return false;
        title = title.trim();
        return Boolean(title) && title !== current().title && edit({ title });
      },

      undo() { return restore('undo', 'redo'); },
      redo() { return restore('redo', 'undo'); },

      remove(id) {
        if (!users.delete(id)) return false;
        pending.set(id, null);
        histories.delete(id);
        persist();
        if (selectedId === id && !users.has(id)) selectedId = firstId;
        return !users.has(id);
      },
    };
  }

  const api = { create, serialize };
  root.ChimeLibrary = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(globalThis);
