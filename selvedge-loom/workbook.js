/* A separate storage item per sample lets different tabs work on different drafts. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Workbook = factory();
})(globalThis, function () {
  'use strict';

  const samplePrefix = 'selvedge-loom.v1.sample.';
  const selectedKey = 'selvedge-loom.v1.selected';
  const historyLimit = 60;
  const descriptions = {
    import: '从 WIF 导入的织样',
    design: '从交织图反推出的织样',
    copy: '另一页面也修改了此织样，两个版本已分别保留。'
  };

  function create(Loom, storage) {
    const samples = new Map();
    const pendingSamples = new Set();
    let selectionPending = false;
    let readFailed = false;

    function read(key) {
      try {
        return storage?.getItem(key);
      } catch {
        readFailed = true;
        return null;
      }
    }

    function parseRecord(text) {
      if (!text || text.length > 32000) return null;
      try {
        return JSON.parse(text);
      } catch {
        return null;
      }
    }

    function addSample(id, description, original, draft, kind = 'preset') {
      samples.set(id, {
        id, description, kind, lastSaved: Loom.clone(draft),
        original: Loom.clone(original), draft: Loom.clone(draft),
        past: [], future: []
      });
    }

    for (const preset of Loom.presets) {
      const saved = parseRecord(read(samplePrefix + preset.id));
      const draft = Loom.validateDraft(saved?.draft) ? saved.draft : preset.draft;
      addSample(preset.id, preset.description, preset.draft, draft);
    }

    const customIds = [];
    try {
      for (let i = 0; i < (storage?.length ?? 0); i++) {
        const key = storage.key(i);
        if (!key?.startsWith(samplePrefix)) continue;
        const id = key.slice(samplePrefix.length);
        if (/^(?:import|copy|design)-[a-z0-9-]{1,80}$/.test(id)) customIds.push(id);
      }
    } catch {
      readFailed = true;
    }
    for (const id of customIds.sort()) {
      const saved = parseRecord(read(samplePrefix + id));
      if (Loom.validateDraft(saved?.original) && Loom.validateDraft(saved?.draft)) {
        const kind = id.split('-', 1)[0];
        addSample(id, descriptions[kind], saved.original, saved.draft, kind);
      }
    }

    let active = samples.get(read(selectedKey)) || samples.get(Loom.presets[0].id);

    function uniqueId(prefix) {
      let id;
      do {
        const suffix = globalThis.crypto?.randomUUID?.() || Math.random().toString(36).slice(2);
        id = prefix + '-' + Date.now().toString(36) + '-' + suffix;
      } while (samples.has(id) || read(samplePrefix + id));
      return id;
    }

    function copyTitle(draft) {
      const suffix = ' · 并行副本';
      if (draft.name.endsWith(suffix)) return draft;
      const base = draft.name.slice(0, 100 - suffix.length).replace(/[\uD800-\uDBFF]$/u, '').trimEnd();
      return { ...draft, name: base + suffix };
    }

    function fork(sample, remoteDraft) {
      // Keep the other tab’s revision at the original ID. Move this tab’s editing
      // session (including its undo stack) under a separate, exportable title.
      addSample(sample.id, sample.description, sample.original, remoteDraft, sample.kind);
      sample.id = uniqueId('copy');
      sample.description = descriptions.copy;
      sample.kind = 'copy';
      sample.original = copyTitle(sample.original);
      sample.draft = copyTitle(sample.draft);
      sample.past = sample.past.map(copyTitle);
      sample.future = sample.future.map(copyTitle);
      samples.set(sample.id, sample);
      if (sample === active) selectionPending = true;
    }

    function flush() {
      if (!storage) return;
      for (const sample of pendingSamples) {
        try {
          // localStorage does not provide an atomic compare-and-swap.
          const saved = parseRecord(storage.getItem(samplePrefix + sample.id));
          if (Loom.validateDraft(saved?.draft)) {
            const latest = Loom.clone(saved.draft);
            if (!sameDraft(latest, sample.lastSaved) && !sameDraft(latest, sample.draft)) fork(sample, latest);
          }
          const record = { draft: sample.draft };
          if (sample.kind !== 'preset') record.original = sample.original;
          storage.setItem(samplePrefix + sample.id, JSON.stringify(record));
          sample.lastSaved = sample.draft;
          pendingSamples.delete(sample);
        } catch {
          // Keep the editable draft and retry on the next action.
        }
      }
      if (selectionPending && !pendingSamples.has(active)) {
        try {
          storage.setItem(selectedKey, active.id);
          selectionPending = false;
        } catch {
          // Retry selection after storage becomes writable.
        }
      }
    }

    function saveActive() {
      pendingSamples.add(active);
      flush();
    }

    function select(id) {
      if (!samples.has(id)) return false;
      active = samples.get(id);
      selectionPending = true;
      flush();
      return true;
    }

    // Loom.clone gives every draft the same field order for comparisons.
    function sameDraft(first, second) {
      return JSON.stringify(first) === JSON.stringify(second);
    }

    function edit(nextDraft) {
      if (!Loom.validateDraft(nextDraft)) return false;
      const next = Loom.clone(nextDraft);
      if (sameDraft(next, active.draft)) return false;
      active.past.push(active.draft);
      if (active.past.length > historyLimit) active.past.shift();
      active.future.length = 0;
      active.draft = next;
      saveActive();
      return true;
    }

    function moveInHistory(from, to) {
      if (!from.length) return false;
      to.push(active.draft);
      active.draft = from.pop();
      saveActive();
      return true;
    }

    function addCustom(draft, kind) {
      if (!Loom.validateDraft(draft)) throw new TypeError('织样数据无效。');
      const id = uniqueId(kind);
      addSample(id, descriptions[kind], draft, draft, kind);
      active = samples.get(id);
      selectionPending = true;
      saveActive();
      return id;
    }

    return {
      get currentId() { return active.id; },
      get draft() { return Loom.clone(active.draft); },
      get entries() {
        return Array.from(samples.values(), sample => ({
          id: sample.id, name: sample.draft.name, description: sample.description,
          modified: !sameDraft(sample.original, sample.draft), imported: sample.kind === 'import',
          parallel: sample.kind === 'copy', generated: sample.kind === 'design',
          draft: Loom.clone(sample.draft)
        }));
      },
      get canUndo() { return active.past.length > 0; },
      get canRedo() { return active.future.length > 0; },
      get canReset() { return !sameDraft(active.original, active.draft); },
      get storageFailed() { return !storage || readFailed || pendingSamples.size > 0 || selectionPending; },
      select, edit,
      addImported(draft) { return addCustom(draft, 'import'); },
      addGenerated(draft) { return addCustom(draft, 'design'); },
      undo() { return moveInHistory(active.past, active.future); },
      redo() { return moveInHistory(active.future, active.past); },
      reset() { return edit(active.original); }
    };
  }

  return { create };
});
