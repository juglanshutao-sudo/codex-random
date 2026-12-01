(function () {
  'use strict';

  function lastStart(sample) {
    return sample.firstYear + sample.reference.length - sample.years.length;
  }

  function integerIn(value, min, max) {
    return Number.isSafeInteger(value) && value >= min && value <= max;
  }

  function hasFields(value, fields) {
    return value !== null && typeof value === 'object' && !Array.isArray(value) &&
      Object.keys(value).length === fields.length && fields.every(key => Object.hasOwn(value, key));
  }

  function readSaved(raw, catalog) {
    if (typeof raw !== 'string' || raw.length > 65536) return null;
    let saved;
    try {
      saved = JSON.parse(raw);
    } catch {
      return null;
    }
    if (!hasFields(saved, ['version', 'selected', 'records']) || saved.version !== 1 ||
        !catalog.has(saved.selected) || !Array.isArray(saved.records) ||
        saved.records.length !== catalog.size) return null;

    const entries = new Map();
    for (const record of saved.records) {
      if (!hasFields(record, ['id', 'start', 'ring', 'trials'])) return null;
      const sample = catalog.get(record.id);
      if (!sample || entries.has(record.id)) return null;
      const first = sample.firstYear;
      const last = lastStart(sample);
      if (!integerIn(record.start, first, last) || !integerIn(record.ring, 0, sample.years.length - 1) ||
          !Array.isArray(record.trials) || record.trials.length > last - first + 1 ||
          !record.trials.every(year => integerIn(year, first, last)) ||
          new Set(record.trials).size !== record.trials.length) return null;
      entries.set(record.id, record);
    }
    return { selected: saved.selected, entries };
  }

  /** Provide the specimen catalog and a localStorage string (null on first use).
   * current() and records() return independent snapshots in catalog order.
   * select(), place() and inspect() return true when they change a value.
   * submit() returns {correct, fresh, solved}. Serialize after successful edits.
   */
  function create(samples, raw = null) {
    const catalog = new Map(samples.map(sample => [sample.id, sample]));
    const saved = raw === null ? null : readSaved(raw, catalog);
    let selected = saved ? saved.selected : samples[0].id;
    const entries = saved ? saved.entries : new Map(samples.map(sample => [sample.id, {
      id: sample.id,
      start: sample.initial,
      ring: sample.marks?.[0] ?? Math.floor(sample.years.length / 2),
      trials: [],
    }]));

    function snapshot(id) {
      const entry = entries.get(id);
      return { ...entry, trials: entry.trials.slice(), solved: entry.trials.includes(catalog.get(id).answer) };
    }

    function adjust(key, value, min, max) {
      if (!Number.isFinite(value)) return false;
      const next = Math.max(min, Math.min(max, Math.round(value)));
      const entry = entries.get(selected);
      if (entry[key] === next) return false;
      entry[key] = next;
      return true;
    }

    return {
      invalidSave: raw !== null && saved === null,
      current: () => snapshot(selected),
      records: () => samples.map(sample => snapshot(sample.id)),
      select(id) {
        if (selected === id || !catalog.has(id)) return false;
        selected = id;
        return true;
      },
      place(start) {
        const sample = catalog.get(selected);
        return adjust('start', start, sample.firstYear, lastStart(sample));
      },
      inspect(ringIndex) {
        return adjust('ring', ringIndex, 0, catalog.get(selected).years.length - 1);
      },
      submit() {
        const entry = entries.get(selected);
        const answer = catalog.get(selected).answer;
        const fresh = !entry.trials.includes(entry.start);
        if (fresh) entry.trials.push(entry.start);
        return { correct: entry.start === answer, fresh, solved: entry.trials.includes(answer) };
      },
      serialize() {
        return JSON.stringify({ version: 1, selected, records: samples.map(sample => entries.get(sample.id)) });
      },
    };
  }

  const api = { create };
  globalThis.TreeNotebook = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
