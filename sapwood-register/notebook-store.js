(function () {
  'use strict';

  const Notebook = typeof module === 'object' && module.exports ? require('./session.js') : globalThis.TreeNotebook;

  // The main key stays a readable v1 notebook. A receipt for each submitted year
  // and separate keys for editable fields survive overlapping checkpoint writes.
  function open(samples, storage, key) {
    const prefix = key + '/';
    const generationKey = prefix + 'generation';
    const initial = JSON.parse(Notebook.create(samples).serialize());
    let previous = null;
    let readable = false;
    let hasSave = false;

    function sampleKey(id) {
      return prefix + 'specimen/' + encodeURIComponent(id) + '/';
    }

    function taggedValue(name, generation) {
      const prefixTag = generation + '|';
      const raw = storage.getItem(name);
      return raw !== null && raw.startsWith(prefixTag) ? raw.slice(prefixTag.length) : null;
    }

    function readNumber(name, generation, min, max, fallback) {
      const value = taggedValue(name, generation);
      const number = Number(value);
      return value !== null && String(number) === value && Number.isSafeInteger(number) &&
        number >= min && number <= max ? number : fallback;
    }

    function readMain() {
      const storedGeneration = storage.getItem(generationKey);
      const raw = storage.getItem(key);
      const generation = storedGeneration ?? '0';
      const notebook = Notebook.create(samples, raw);
      hasSave = raw !== null;
      readable = true;
      return { notebook, generation, storedGeneration };
    }

    function read() {
      const { notebook, generation } = readMain();
      if (!hasSave || notebook.invalidSave) return notebook;

      const data = JSON.parse(notebook.serialize());
      const selected = taggedValue(prefix + 'selected', generation);
      if (samples.some(sample => sample.id === selected)) data.selected = selected;
      for (const [index, record] of data.records.entries()) {
        const sample = samples[index];
        const base = sampleKey(sample.id);
        const last = sample.firstYear + sample.reference.length - sample.years.length;
        record.start = readNumber(base + 'start', generation, sample.firstYear, last, record.start);
        record.ring = readNumber(base + 'ring', generation, 0, sample.years.length - 1, record.ring);
        for (let year = sample.firstYear; year <= last; year++) {
          if (!record.trials.includes(year) && taggedValue(base + 'trial/' + year, generation) === '1') {
            record.trials.push(year);
          }
        }
      }
      return Notebook.create(samples, JSON.stringify(data));
    }

    function remember(notebook) {
      previous = JSON.parse(notebook.serialize());
      return notebook;
    }

    return {
      get readable() { return readable; },
      get hasSave() { return hasSave; },
      handles(eventKey) {
        return eventKey === null || eventKey === key ||
          (typeof eventKey === 'string' && eventKey.startsWith(prefix));
      },
      load() {
        try {
          const notebook = read();
          if (previous && hasSave && !notebook.invalidSave) notebook.select(previous.selected);
          return remember(notebook);
        } catch {
          readable = false;
          return Notebook.create(samples, previous ? JSON.stringify(previous) : null);
        }
      },
      write(notebook) {
        if (!storage) throw new Error('Notebook storage is unavailable');
        const latest = readMain();
        let generation = latest.generation;
        if (latest.notebook.invalidSave || (!hasSave && latest.storedGeneration !== null)) {
          // Invalidate all mirrors in place. Reusing the same keys bounds storage.
          const counter = Number(generation);
          generation = String(Number.isSafeInteger(counter) ? counter + 1 : Date.now());
          storage.setItem(generationKey, generation);
        }
        if (!hasSave || latest.notebook.invalidSave) storage.setItem(key, JSON.stringify(initial));
        if (latest.storedGeneration === null) storage.setItem(generationKey, generation);

        const before = previous ?? initial;
        const after = JSON.parse(notebook.serialize());
        function put(name, value) {
          storage.setItem(name, generation + '|' + value);
        }
        if (before.selected !== after.selected) put(prefix + 'selected', after.selected);
        for (const [index, record] of after.records.entries()) {
          const original = before.records[index];
          const base = sampleKey(record.id);
          for (const field of ['start', 'ring']) {
            if (record[field] !== original[field]) put(base + field, record[field]);
          }
          for (const year of record.trials) {
            if (!original.trials.includes(year)) put(base + 'trial/' + year, 1);
          }
        }
        storage.setItem(key, read().serialize());
        const merged = read();
        merged.select(after.selected);
        return remember(merged);
      },
    };
  }

  const api = { open };
  globalThis.TreeStore = api;
  if (typeof module === 'object' && module.exports) module.exports = api;
})();
