(() => {
  'use strict';

  const keyPrefix = 'punch-tape:v1:score:';
  const activeKey = 'punch-tape:v1:active';
  const customId = /^user-[a-z0-9-]{5,80}$/;
  const maxUserScores = 48;
  const historyDepth = 64;
  const maxFileChars = 160 * 1024;

  function check(valid, message) {
    if (!valid) throw new Error(message);
  }

  function integer(value, min, max) {
    return Number.isInteger(value) && value >= min && value <= max;
  }

  function titleText(value, required, maxLength) {
    check(typeof value === 'string', '曲名必须是文字。');
    const clean = value.trim();
    check(!required || clean.length > 0, '请填写曲名。');
    check(clean.length <= maxLength, '曲名太长，请缩短后重试。');
    check(!/[\u0000-\u001f\u007f]/.test(clean), '曲名含有无效字符。');
    return clean;
  }

  function metadata(input) {
    check(integer(input.bpm, 40, 200), '速度应为 40 至 200 的整数。');
    check(integer(input.steps, 8, 128) && input.steps % 8 === 0, '纸带长度应为 1 至 16 个完整小节。');
    return {
      title: titleText(input.title, true, 60),
      titleEn: titleText(input.titleEn ?? '', false, 100),
      bpm: input.bpm,
      steps: input.steps
    };
  }

  function validateCell(step, pitch, steps) {
    check(integer(step, 0, steps - 1) && integer(pitch, 0, 14), '孔位超出了纸带范围。');
  }

  function order(a, b) {
    return a.step - b.step || a.pitch - b.pitch;
  }

  function readScore(id, input) {
    check(input && typeof input === 'object', '缺少曲谱数据。');
    const fields = metadata(input);
    check(Array.isArray(input.notes) && input.notes.length <= fields.steps * 15, '孔位数量无效。');
    const seen = new Set();
    const notes = input.notes.map(note => {
      check(note && typeof note === 'object', '孔位格式无效。');
      const { step, pitch } = note;
      validateCell(step, pitch, fields.steps);
      const cell = step * 15 + pitch;
      check(!seen.has(cell), '曲谱中含有重复孔位。');
      seen.add(cell);
      return Object.freeze({ step, pitch });
    });
    return Object.freeze({ id, ...fields, notes: Object.freeze(notes.sort(order)) });
  }

  function open(presets, storage, onSaveError) {
    if (storage === undefined) {
      try { storage = globalThis.localStorage; }
      catch { storage = null; }
    }
    const originals = new Map(presets.map(score => [score.id, readScore(score.id, score)]));
    const scores = new Map(originals);
    const history = new Map();
    const pending = new Map();
    let active = originals.keys().next().value;
    let available = Boolean(storage);

    function restore() {
      if (!storage) return;
      try {
        const keys = [];
        for (let i = 0; i < storage.length; i++) {
          const key = storage.key(i);
          if (key?.startsWith(keyPrefix)) keys.push(key);
        }
        for (const key of keys.sort()) {
          const id = key.slice(keyPrefix.length);
          if (!originals.has(id) && (!customId.test(id) || scores.size >= originals.size + maxUserScores)) continue;
          const raw = storage.getItem(key);
          try {
            if (raw && raw.length <= maxFileChars) scores.set(id, readScore(id, JSON.parse(raw)));
          } catch { /* A damaged strip must not prevent recovery of the other scores. */ }
        }
        const savedId = storage.getItem(activeKey);
        if (scores.has(savedId)) active = savedId;
      } catch { available = false; }
    }
    restore();

    // Keep failed writes queued. Separate keys avoid overwriting a different
    // composition if two windows edit their libraries at the same time.
    function save() {
      if (!storage) return;
      try {
        for (const [key, value] of pending) {
          if (value === null) storage.removeItem(key);
          else storage.setItem(key, value);
          pending.delete(key);
        }
        available = true;
      } catch (error) {
        available = false;
        if (typeof onSaveError === 'function') onSaveError(error);
      }
    }

    function current() { return scores.get(active); }

    function select(id) {
      check(scores.has(id), '找不到这份纸带。');
      active = id;
      pending.set(activeKey, id);
      save();
      return current();
    }

    function storeScore(score) {
      scores.set(score.id, score);
      pending.set(keyPrefix + score.id, JSON.stringify(score));
    }

    function stack() {
      if (!history.has(active)) history.set(active, { undo: [], redo: [] });
      return history.get(active);
    }

    function commit(score) {
      const { undo, redo } = stack();
      undo.push(current());
      if (undo.length > historyDepth) undo.shift();
      redo.length = 0;
      storeScore(Object.freeze(score));
      save();
      return current();
    }

    function moveHistory(from, to) {
      const stacks = stack();
      if (!stacks[from].length) return current();
      stacks[to].push(current());
      storeScore(stacks[from].pop());
      save();
      return current();
    }

    function addScore(input) {
      check(scores.size - originals.size < maxUserScores, '曲目架已满，请先备份并删除一份自编纸带。');
      const random = globalThis.crypto?.randomUUID?.() ?? Math.random().toString(36).slice(2);
      const id = 'user-' + Date.now().toString(36) + '-' + random;
      const score = readScore(id, input);
      storeScore(score);
      return select(id);
    }

    function edit(changes) {
      const old = current();
      const fields = metadata({...old, ...changes});
      if (Object.keys(fields).every(key => old[key] === fields[key])) return old;
      const notes = fields.steps < old.steps
        ? Object.freeze(old.notes.filter(note => note.step < fields.steps))
        : old.notes;
      return commit({...old, ...fields, notes});
    }

    function toggle(step, pitch) {
      const old = current();
      validateCell(step, pitch, old.steps);
      const index = old.notes.findIndex(note => note.step === step && note.pitch === pitch);
      const notes = old.notes.slice();
      if (index >= 0) notes.splice(index, 1);
      else {
        notes.push(Object.freeze({step, pitch}));
        notes.sort(order);
      }
      return commit({...old, notes: Object.freeze(notes)});
    }

    function serialize() {
      const {title, titleEn, bpm, steps, notes} = current();
      return JSON.stringify({format: 'punch-tape', version: 1, score: {title, titleEn, bpm, steps, notes}}, null, 2);
    }

    function importScore(text) {
      check(typeof text === 'string' && text.length <= maxFileChars, '曲谱文件太大或格式无效。');
      let file;
      try { file = JSON.parse(text.replace(/^\uFEFF/, '')); }
      catch { throw new Error('无法读取这份 JSON 曲谱。'); }
      check(file?.format === 'punch-tape' && file.version === 1, '请选择孔谱导出的第 1 版 JSON 工程文件。');
      return addScore(file.score);
    }

    function resetPreset() {
      check(originals.has(active), '这份纸带没有预置原谱。');
      const original = originals.get(active);
      return current() === original ? current() : commit(original);
    }

    function deleteCurrent() {
      check(!originals.has(active), '内置曲目可以还原原谱。');
      const ids = [...scores.keys()];
      const next = ids[ids.indexOf(active) - 1];
      pending.set(keyPrefix + active, null);
      scores.delete(active);
      history.delete(active);
      return select(next);
    }

    return {
      current, list: () => [...scores.values()], select, edit, toggle, serialize, importScore,
      newScore: title => addScore({title, titleEn: '', bpm: 84, steps: 32, notes: []}),
      resetPreset, deleteCurrent, isPreset: (id = active) => originals.has(id),
      undo: () => moveHistory('undo', 'redo'), redo: () => moveHistory('redo', 'undo'),
      canUndo: () => Boolean(stack().undo.length), canRedo: () => Boolean(stack().redo.length),
      isSaved: () => available && pending.size === 0
    };
  }

  globalThis.PunchLibrary = Object.freeze({open});
})();
