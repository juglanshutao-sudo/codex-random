(() => {
  "use strict";

  const FORMAT = "float-ink";
  const VERSION = 1;
  const MAX_HISTORY = 128;
  const HEIGHT = 2 / 3;
  const EPSILON = 1e-6;
  const BATHS = ["stone", "feather", "tide", "clear"];
  const DEFAULT_BASE = Object.freeze({ id: "stone", seed: 1847 });

  function checkedBath(bath) {
    if (!bath || !BATHS.includes(bath.id)) throw new Error("Unknown bath pattern.");
    const seed = bath.seed;
    const numeric = Number.isInteger(seed) && seed >= 0 && seed <= 0xffffffff;
    const named = typeof seed === "string" && seed.trim().length > 0 && seed.length <= 64;
    if (!numeric && !named) throw new Error("Invalid bath seed.");
    return Object.freeze({ id: bath.id, seed });
  }

  function bounded(value, maximum, name) {
    if (!Number.isFinite(value) || value < 0 || value > maximum) {
      throw new Error("Invalid " + name + " coordinate.");
    }
    return value;
  }

  function checkedDelta(start, delta, maximum, name) {
    if (!Number.isFinite(delta)) throw new Error("Invalid stroke " + name + ".");
    const end = start + delta;
    if (end < -EPSILON || end > maximum + EPSILON) {
      throw new Error("Stroke endpoint lies outside the bath.");
    }
    // Pointer math can place a boundary endpoint just beyond the edge.
    if (end < 0) return -start;
    if (end > maximum) return maximum - start;
    return delta;
  }

  function checkedAction(action) {
    if (!action || typeof action !== "object") throw new Error("Invalid history action.");
    const type = action.type;
    if (type === "bath") return Object.freeze({ type, ...checkedBath(action) });
    if (type !== "drop" && type !== "stylus" && type !== "comb") {
      throw new Error("Unknown history action.");
    }
    const x = bounded(action.x, 1, "x");
    const y = bounded(action.y, HEIGHT, "y");
    const r = action.r;
    if (!Number.isFinite(r) || r < 0.0005 || r > 0.25) throw new Error("Invalid tool radius.");
    if (type === "drop") {
      if (typeof action.color !== "string" || !/^#[0-9a-f]{6}$/i.test(action.color)) {
        throw new Error("Invalid pigment color.");
      }
      return Object.freeze({ type, x, y, r, color: action.color.toLowerCase() });
    }
    const dx = checkedDelta(x, action.dx, 1, "dx");
    const dy = checkedDelta(y, action.dy, HEIGHT, "dy");
    return Object.freeze({ type, x, y, dx, dy, r });
  }

  function snapshot(base, history, cursor) {
    return Object.freeze({ base, history: Object.freeze(history), cursor });
  }

  function create(base = DEFAULT_BASE) {
    return snapshot(checkedBath(base), [], 0);
  }

  function append(state, action) {
    if (state.cursor >= MAX_HISTORY) {
      throw new Error("This draft has reached 128 actions. Undo a step to make another edit.");
    }
    const history = state.history.slice(0, state.cursor);
    history.push(checkedAction(action));
    return snapshot(state.base, history, history.length);
  }

  function undo(state) {
    if (state.cursor === 0) return state;
    return snapshot(state.base, state.history, state.cursor - 1);
  }

  function redo(state) {
    if (state.cursor === state.history.length) return state;
    return snapshot(state.base, state.history, state.cursor + 1);
  }

  function recipe(state) {
    let base = state.base;
    let firstMark = 0;
    for (let index = state.cursor - 1; index >= 0; index--) {
      if (state.history[index].type === "bath") {
        base = state.history[index];
        firstMark = index + 1;
        break;
      }
    }
    return { id: base.id, seed: base.seed, ops: state.history.slice(firstMark, state.cursor) };
  }

  // Version 1 records the entire timeline, including redoable actions.
  function serialize(state) {
    const { base, history, cursor } = state;
    return JSON.stringify({ format: FORMAT, version: VERSION, base, history, cursor });
  }

  function restore(json) {
    if (typeof json !== "string") throw new Error("The saved draft must contain JSON text.");
    if (json.length > 65536) throw new Error("The saved draft exceeds its size limit.");
    let draft;
    try {
      draft = JSON.parse(json);
    } catch {
      throw new Error("The saved draft contains invalid JSON.");
    }
    if (draft?.format !== FORMAT) throw new Error("Unknown saved draft format.");
    if (draft.version !== VERSION) throw new Error("Unsupported saved draft version.");
    if (!Array.isArray(draft.history)) throw new Error("The saved draft has invalid history.");
    if (draft.history.length > MAX_HISTORY) throw new Error("The history exceeds 128 actions.");
    if (!Number.isInteger(draft.cursor) || draft.cursor < 0 || draft.cursor > draft.history.length) {
      throw new Error("The saved draft has an invalid history cursor.");
    }
    return snapshot(checkedBath(draft.base), draft.history.map(checkedAction), draft.cursor);
  }

  const api = Object.freeze({ create, append, undo, redo, recipe, serialize, restore, maxHistory: MAX_HISTORY });
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else globalThis.FloatState = api;
})();
