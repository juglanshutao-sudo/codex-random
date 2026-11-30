(() => {
  'use strict';

  const FORMAT = 'shuttle-score';
  const VERSION = 1;
  const DRAFT = 'shuttle-score.v1.draft';
  const SAVED = 'shuttle-score.v1.saved.';
  const LIMIT = 48;

  function isRecord(value) {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
  }

  function validated(value, normalize) {
    if (!isRecord(value)) throw new Error('The pattern must be an object.');
    const pattern = normalize(value);
    if (!isRecord(pattern)) throw new Error('The pattern contains invalid data.');
    return pattern;
  }

  function encode(pattern) {
    if (!isRecord(pattern)) throw new Error('The pattern must be an object.');
    const sheet = { format: FORMAT, version: VERSION, pattern };
    // Stable field ordering makes equivalent sheets identical across imports and saves.
    return JSON.stringify(sheet, (_key, value) => {
      if (!isRecord(value)) return value;
      return Object.fromEntries(Object.keys(value).sort().map(key => [key, value[key]]));
    }, 2);
  }

  function unpack(sheet, normalize) {
    if (!isRecord(sheet) || sheet.format !== FORMAT) {
      throw new Error('Choose a Shuttle Score pattern sheet.');
    }
    if (sheet.version !== VERSION) throw new Error('Unsupported pattern sheet version.');
    return validated(sheet.pattern, normalize);
  }

  function decode(text, normalize) {
    let sheet;
    try {
      sheet = JSON.parse(text.trim());
    } catch {
      throw new Error('The pattern sheet must contain valid JSON.');
    }
    return unpack(sheet, normalize);
  }

  function fingerprint(text) {
    // FNV-1a is only an index. A matching key is never proof of identity.
    let hash = 2166136261;
    for (let i = 0; i < text.length; i++) {
      hash = Math.imul(hash ^ text.charCodeAt(i), 16777619);
    }
    return (hash >>> 0).toString(16).padStart(8, '0');
  }

  function create(storage, normalize) {
    function access(operation) {
      try {
        return operation(storage);
      } catch {
        throw new Error('Browser storage is unavailable or full.');
      }
    }

    function entries() {
      const result = [];
      const length = access(store => store.length);
      for (let i = 0; i < length; i++) {
        const key = access(store => store.key(i));
        if (typeof key !== 'string' || !key.startsWith(SAVED)) continue;
        const raw = access(store => store.getItem(key));
        try {
          const record = JSON.parse(raw);
          const pattern = unpack(record, normalize);
          const savedAt = Number.isSafeInteger(record.savedAt) ? record.savedAt : 0;
          result.push({ key, pattern, savedAt });
        } catch {
          // Leave unreadable records intact so a damaged entry cannot erase other work.
        }
      }
      return result.sort((left, right) => right.savedAt - left.savedAt || left.key.localeCompare(right.key));
    }

    return {
      loadDraft() {
        try {
          return decode(access(store => store.getItem(DRAFT)), normalize);
        } catch {
          return null;
        }
      },
      saveDraft(value) {
        const sheet = encode(validated(value, normalize));
        access(store => store.setItem(DRAFT, sheet));
      },
      list() {
        return entries().map(({ key, pattern }) => ({ key, pattern }));
      },
      save(value) {
        const pattern = validated(value, normalize);
        const sheet = encode(pattern);
        const current = entries();
        const same = current.find(entry => encode(entry.pattern) === sheet);
        if (same) return same.key;
        if (current.length >= LIMIT) throw new Error('The library is full. Remove a pattern to save another (48 maximum).');

        const base = SAVED + fingerprint(sheet);
        let key = base;
        let suffix = 0;
        while (access(store => store.getItem(key)) !== null) key = `${base}.${++suffix}`;
        const savedAt = Math.max(Date.now(), (current[0]?.savedAt ?? 0) + 1);
        const record = JSON.stringify({ format: FORMAT, version: VERSION, pattern, savedAt });
        access(store => store.setItem(key, record));
        return key;
      },
      remove(key) {
        if (typeof key === 'string' && key.startsWith(SAVED)) {
          access(store => store.removeItem(key));
        }
      }
    };
  }

  globalThis.LoomLibrary = Object.freeze({ create, encode, decode });
})();
