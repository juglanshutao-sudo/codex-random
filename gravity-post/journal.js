(function (root) {
  "use strict";

  const key = "gravity-post.journal";
  const maxFlights = 30;
  const maxChars = 32768;

  function onGrid(value, min, max) {
    if (!Number.isFinite(value) || value < min || value > max) return false;
    return Math.abs(Math.round(value * 10) / 10 - value) < 1e-9;
  }

  function coordinates(b, v) {
    if (!onGrid(b, -5, 5) || !onGrid(v, 4, 10)) return null;
    return { b: Math.round(b * 10) / 10 || 0, v: Math.round(v * 10) / 10 };
  }

  function recent(flights) {
    const seen = new Set();
    const unique = [];
    // Stable sorting keeps the newest insertion first when two runs share a millisecond.
    for (const flight of flights.sort((a, b) => b.time - a.time)) {
      const id = [flight.mission, flight.b, flight.v].join("/");
      if (seen.has(id)) continue;
      seen.add(id);
      unique.push(flight);
      if (unique.length === maxFlights) break;
    }
    return unique;
  }

  function open(missions, storage) {
    if (storage === undefined) {
      try { storage = root.localStorage; } catch { storage = null; }
    }
    const defaults = () => ({
      active: 0, frame: "planet",
      drafts: missions.map(m => ({ b: m.defaultB, v: m.defaultV })), flights: []
    });
    const inRange = i => Number.isInteger(i) && i >= 0 && i < missions.length;
    const isFrame = frame => frame === "planet" || frame === "inertial";
    const encode = data => JSON.stringify({ version: 1, ...data });
    let state = defaults();
    let status;

    function read() {
      if (!storage) return "unavailable";
      let raw;
      try { raw = storage.getItem(key); } catch { return "unavailable"; }
      state = defaults();
      if (raw === null) return "ready";
      if (typeof raw !== "string" || raw.length > maxChars) return "recovered";
      let data;
      try { data = JSON.parse(raw); } catch { return "recovered"; }
      if (data?.version !== 1) return "recovered";

      if (inRange(data.active)) state.active = data.active;
      if (isFrame(data.frame)) state.frame = data.frame;
      if (Array.isArray(data.drafts)) {
        state.drafts = state.drafts.map((fallback, i) => {
          const draft = data.drafts[i];
          return coordinates(draft?.b, draft?.v) || fallback;
        });
      }
      if (Array.isArray(data.flights)) {
        const valid = [];
        for (const row of data.flights) {
          if (!inRange(row?.mission) || !Number.isSafeInteger(row.time) ||
              row.time < 0 || row.time > 8640000000000000) continue;
          const draft = coordinates(row.b, row.v);
          if (draft) valid.push({ mission: row.mission, ...draft, time: row.time });
        }
        state.flights = recent(valid);
      }
      return encode(state) === raw ? "ready" : "recovered";
    }

    status = read();
    let fields = {};
    const drafts = new Map();
    let flights = [];

    function save() {
      // Re-read other tabs' edits and overlay only this tab's pending changes.
      const loaded = read();
      Object.assign(state, fields);
      for (const [index, draft] of drafts) state.drafts[index] = draft;
      state.flights = recent([...flights, ...state.flights]);
      status = loaded;
      if (loaded === "unavailable") return status;
      try {
        storage.setItem(key, encode(state));
        fields = {};
        drafts.clear();
        flights = [];
      } catch {
        status = "save-failed";
      }
      return status;
    }

    function checked(index, b, v) {
      const draft = coordinates(b, v);
      if (!inRange(index) || !draft) throw new RangeError("Invalid flight controls");
      return draft;
    }

    return {
      get state() { return state; },
      get status() { return status; },
      select(index) {
        if (!inRange(index)) throw new RangeError("Unknown mission");
        fields.active = index;
        return save();
      },
      setFrame(frame) {
        if (!isFrame(frame)) throw new RangeError("Unknown reference frame");
        fields.frame = frame;
        return save();
      },
      setDraft(index, b, v) {
        drafts.set(index, checked(index, b, v));
        return save();
      },
      record(index, b, v) {
        const draft = checked(index, b, v);
        flights = recent([{ mission: index, ...draft, time: Date.now() }, ...flights]);
        return save();
      },
      restore(flight) {
        const draft = checked(flight?.mission, flight?.b, flight?.v);
        fields.active = flight.mission;
        drafts.set(flight.mission, draft);
        return save();
      }
    };
  }

  const api = { open, key };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.FlightJournal = api;
})(typeof window === "undefined" ? globalThis : window);
