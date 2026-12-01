// Persist only editable values and extra film IDs. Specimen geometry comes from
// the catalog on every load, so a saved edit also works with updated artwork.
(function () {
  'use strict';

  const storageKey = 'polar-room.v1';
  const limits = { dx: [-280, 280], dy: [-160, 160], axis: [-90, 90], gain: [.5, 2] };
  const identity = { dx: 0, dy: 0, axis: 0, gain: 1 };
  const filmTints = [[37, 715], [-31, 975], [34, 865], [-44, 1150], [36, 1010], [33, 755]];
  const extraFilms = filmTints.map(([axis, opd], index) => {
    const x = 235 + (index % 3) * 34;
    const y = 214 + Math.floor(index / 3) * 62;
    const tilt = index % 2 === 0 ? -53 : 52;
    return {
      id: 'extra-strip-' + (index + 1),
      name: '实验膜 ' + String(index + 1).padStart(2, '0'),
      extra: true, ...identity,
      shapes: [{ p: [[x, y], [x + 252, y + tilt], [x + 257, y + tilt + 40], [x + 5, y + 40]], axis, opd }]
    };
  });

  function fresh(scene) {
    return { angle: 90, selected: scene.groups[0]?.id ?? null, edits: {}, strips: [] };
  }

  function object(value) {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
  }

  function inRange(value, min, max) {
    return Number.isFinite(value) && value >= min && value <= max;
  }

  function validRecord(record, scene) {
    if (!object(record) || !Number.isInteger(record.angle) || !inRange(record.angle, 0, 180)) return false;
    if (!Array.isArray(record.strips) || record.strips.length > extraFilms.length || !object(record.edits)) return false;
    const ids = new Set(scene.groups.map(group => group.id));
    for (const id of record.strips) {
      if (ids.has(id) || !extraFilms.some(film => film.id === id)) return false;
      ids.add(id);
    }
    if (ids.size ? !ids.has(record.selected) : record.selected !== null) return false;
    for (const [id, change] of Object.entries(record.edits)) {
      if (!ids.has(id) || !object(change)) return false;
      for (const [field, value] of Object.entries(change)) {
        if (!Object.hasOwn(limits, field) || !inRange(value, ...limits[field])) return false;
      }
    }
    return true;
  }

  function create(catalog, storage) {
    const scenes = new Map(catalog.map(scene => [scene.id, scene]));
    let active = catalog[0].id;
    const records = Object.fromEntries(catalog.map(scene => [scene.id, fresh(scene)]));
    const histories = new Map(catalog.map(scene => [scene.id, []]));
    let status = 'ready';
    let raw;
    try {
      if (storage === undefined) storage = globalThis.localStorage;
      raw = storage.getItem(storageKey);
    } catch {
      status = 'unavailable';
    }
    if (raw != null) {
      try {
        if (typeof raw !== 'string' || raw.length > 65536) throw new Error('Invalid saved size');
        const doc = JSON.parse(raw);
        if (doc?.version !== 1 || !object(doc.scenes)) throw new Error('Invalid saved format');
        status = 'saved';
        if (scenes.has(doc.active)) active = doc.active;
        else status = 'recovered';
        for (const scene of catalog) {
          const record = doc.scenes[scene.id];
          if (validRecord(record, scene)) {
            // Whitelist record fields, including when another editor wrote the file.
            records[scene.id] = {
              angle: record.angle, selected: record.selected, edits: record.edits, strips: record.strips
            };
          } else if (record !== undefined) {
            status = 'recovered';
          }
        }
      } catch {
        status = 'recovered';
      }
    }

    let groups;
    let before = null;

    function refreshGroups() {
      const record = records[active];
      const baseGroups = scenes.get(active).groups;
      const extras = record.strips.map(id => extraFilms.find(film => film.id === id));
      groups = [...baseGroups, ...extras].map(group => ({
        ...identity, ...group, ...record.edits[group.id]
      }));
    }

    function save() {
      try {
        storage.setItem(storageKey, JSON.stringify({ version: 1, active, scenes: records }));
        status = 'saved';
      } catch {
        status = 'unavailable';
      }
    }

    function begin() {
      if (before === null) before = JSON.stringify(records[active]);
    }

    function end() {
      if (before === null) return;
      const previous = before;
      before = null;
      if (previous === JSON.stringify(records[active])) return;
      const history = histories.get(active);
      history.push(previous);
      if (history.length > 30) history.shift();
      save();
    }

    function edit(change, geometry = true) {
      const atomic = before === null;
      if (atomic) begin();
      if (change(records[active]) && geometry) refreshGroups();
      if (atomic) end();
    }

    refreshGroups();
    return {
      get scene() { return scenes.get(active); },
      get groups() { return groups; },
      get angle() { return records[active].angle; },
      get selected() { return records[active].selected; },
      get status() { return status; },
      get canUndo() { return histories.get(active).length > 0; },
      get canAdd() { return records[active].strips.length < extraFilms.length; },
      get canRemove() { return records[active].strips.includes(records[active].selected); },
      begin, end,
      selectScene(id) {
        if (id === active || !scenes.has(id)) return;
        end();
        active = id;
        refreshGroups();
        save();
      },
      selectGroup(id) {
        if (id === this.selected || !groups.some(group => group.id === id)) return;
        records[active].selected = id;
        if (before === null) save();
      },
      setAngle(value) {
        if (!Number.isFinite(value)) return;
        edit(record => {
          record.angle = Math.max(0, Math.min(180, Math.round(value)));
        }, false);
      },
      updateGroup(id, patch) {
        const current = groups.find(group => group.id === id);
        if (!current || !object(patch)) return;
        const original = scenes.get(active).groups.find(group => group.id === id) || extraFilms.find(film => film.id === id);
        edit(record => {
          const changes = { ...record.edits[id] };
          let modified = false;
          for (const [field, [min, max]] of Object.entries(limits)) {
            if (!Number.isFinite(patch[field])) continue;
            const value = Math.max(min, Math.min(max, patch[field]));
            if (value === current[field]) continue;
            modified = true;
            if (value === (original[field] ?? identity[field])) delete changes[field];
            else changes[field] = value;
          }
          if (Object.keys(changes).length) record.edits[id] = changes;
          else delete record.edits[id];
          return modified;
        });
      },
      addStrip() {
        const film = extraFilms.find(item => !groups.some(group => group.id === item.id));
        if (!film) return;
        edit(record => {
          record.strips.push(film.id);
          record.selected = film.id;
          return true;
        });
      },
      removeStrip() {
        if (!this.canRemove) return;
        edit(record => {
          const index = record.strips.indexOf(record.selected);
          delete record.edits[record.selected];
          record.strips.splice(index, 1);
          record.selected = record.strips.at(-1) ?? scenes.get(active).groups[0]?.id ?? null;
          return true;
        });
      },
      reset() {
        edit(() => {
          records[active] = fresh(scenes.get(active));
          return true;
        });
      },
      undo() {
        end();
        const snapshot = histories.get(active).pop();
        if (snapshot === undefined) return;
        records[active] = JSON.parse(snapshot);
        refreshGroups();
        save();
      }
    };
  }

  const api = { create, storageKey };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else globalThis.PolarState = api;
})();
