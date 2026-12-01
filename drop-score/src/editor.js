(function (root) {
  'use strict';

  const width = 800, height = 460, railRadius = 9;
  const editable = ['x', 'y', 'angle', 'pitch'];
  const activeKey = 'drop-score.active';
  const draftKey = id => 'drop-score.draft.' + id;
  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
  const inRange = (value, min, max) => Number.isFinite(value) && value >= min && value <= max;

  function copyScore(score) {
    return { ...score, bars: score.bars.map(bar => ({ ...bar })) };
  }

  function validPatch(patch) {
    return patch && typeof patch === 'object' && !Array.isArray(patch) &&
      Object.keys(patch).every(key => editable.includes(key) && Number.isFinite(patch[key]));
  }

  // The endpoints sit half a rail length from its center. A round cap adds
  // another radius in each direction, even when the projected length is zero.
  function normalizeBar(bar, patch) {
    if (!validPatch(patch)) return { ...bar };
    const next = { ...bar, ...patch };
    next.angle = clamp(Math.round(next.angle), -45, 45);
    next.pitch = clamp(Math.round(next.pitch), 0, 7);
    const radians = next.angle * Math.PI / 180;
    const marginX = Math.abs(Math.cos(radians)) * bar.length / 2 + railRadius;
    const marginY = Math.abs(Math.sin(radians)) * bar.length / 2 + railRadius;
    next.x = clamp(next.x, marginX, width - marginX);
    next.y = clamp(next.y, marginY, height - marginY);
    return next;
  }

  const sameEdit = (a, b) => editable.every(key => a[key] === b[key]);
  const sameScore = (a, b) => a.sourceX === b.sourceX &&
    a.bars.every((bar, i) => sameEdit(bar, b.bars[i]));

  function validScore(score, base) {
    if (!score || score.presetId !== base.presetId || !inRange(score.sourceX, 18, 782) ||
        !Array.isArray(score.bars) || score.bars.length !== base.bars.length) return false;
    return score.bars.every((bar, index) => {
      const original = base.bars[index];
      return bar && bar.id === original.id && bar.length === original.length &&
        editable.every(key => Number.isFinite(bar[key])) && sameEdit(bar, normalizeBar(bar, {}));
    });
  }

  function create(layouts, storage) {
    const sessions = new Map();
    const readIssues = new Map();
    const writeIssues = new Map();
    if (storage === undefined) {
      try { storage = root.localStorage; } catch { storage = null; }
    }

    function read(key, valid) {
      let raw;
      try {
        raw = storage.getItem(key);
      } catch {
        readIssues.set(key, '浏览器暂时无法读取本地草稿。');
        return null;
      }
      if (raw === null) return null;
      try {
        const data = JSON.parse(raw);
        if (data && data.version === 1 && valid(data)) return data;
      } catch { /* Malformed JSON follows the same fallback as an invalid score. */ }
      readIssues.set(key, key === activeKey
        ? '上次的谱面选择无法读取，已打开第一张谱面。'
        : '这张谱面的草稿无法读取，已载入原谱。');
      return null;
    }

    function write(key, data) {
      try {
        storage.setItem(key, JSON.stringify({ version: 1, ...data }));
        writeIssues.delete(key);
        readIssues.delete(key);
      } catch {
        writeIssues.set(key, key === activeKey
          ? '浏览器暂时无法记住当前选中的谱面。'
          : '浏览器暂时无法保存这张谱面，改动保留在当前页面。');
      }
    }

    for (const layout of layouts) {
      const base = copyScore(layout.score);
      const saved = read(draftKey(layout.id), data => validScore(data.score, base));
      // Restore only the editable fields, preserving the authored instrument
      // identity and geometry even when a stored document has extra properties.
      const score = saved ? {
        ...base, sourceX: saved.score.sourceX,
        bars: base.bars.map((bar, index) => {
          const { x, y, angle, pitch } = saved.score.bars[index];
          return { ...bar, x, y, angle, pitch };
        })
      } : base;
      sessions.set(layout.id, { base, score, history: [] });
    }
    const selection = read(activeKey, data => sessions.has(data.activeId));
    let activeId = selection ? selection.activeId : layouts[0].id;
    const current = () => sessions.get(activeId);
    const issue = issues => issues.get(draftKey(activeId)) || issues.get(activeKey) || null;

    function commit(next) {
      const session = current();
      if (sameScore(next, session.score)) return false;
      session.history.push(session.score);
      session.score = next;
      write(draftKey(activeId), { score: next });
      return true;
    }

    return {
      get score() { return copyScore(current().score); },
      get activeId() { return activeId; },
      get canUndo() { return current().history.length > 0; },
      get dirty() { return !sameScore(current().score, current().base); },
      get loadIssue() { return issue(readIssues); },
      get saveIssue() { return issue(writeIssues); },
      select(id) {
        if (!sessions.has(id) || id === activeId) return false;
        activeId = id;
        write(activeKey, { activeId });
        return true;
      },
      updateBar(id, patch) {
        const { score } = current();
        const index = score.bars.findIndex(bar => bar.id === id);
        if (index < 0 || !validPatch(patch)) return false;
        const bars = score.bars.slice();
        bars[index] = normalizeBar(bars[index], patch);
        return commit({ ...score, bars });
      },
      setSource(x) {
        if (!Number.isFinite(x)) return false;
        return commit({ ...current().score, sourceX: clamp(x, 18, 782) });
      },
      reset() { return commit(current().base); },
      undo() {
        const session = current();
        if (!session.history.length) return false;
        session.score = session.history.pop();
        write(draftKey(activeId), { score: session.score });
        return true;
      }
    };
  }

  const api = { create, normalizeBar };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.DropEditor = api;
})(globalThis);
