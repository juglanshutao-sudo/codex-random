(function () {
  "use strict";

  const levelTolerance = 1.5;
  const owns = (object, key) => Object.prototype.hasOwnProperty.call(object, key);

  function initial(study) {
    const pivots = Object.fromEntries(study.arms.map(arm => [arm.id, arm.start]));
    const slots = [];
    for (const arm of study.arms) {
      for (const load of arm.loads) {
        if (load.leaf !== undefined) slots.push([load.leaf, load.leaf]);
      }
    }
    return { pivots, leaves: Object.fromEntries(slots) };
  }

  function setPivot(study, state, id, value) {
    if (!study.arms.some(arm => arm.id === id)) return state;
    if (typeof value !== "number" && !(typeof value === "string" && value.trim())) {
      return state;
    }
    const number = Number(value);
    if (!Number.isFinite(number)) return state;
    const pivot = Math.round(10 * Math.max(10, Math.min(90, number))) / 10;
    return { ...state, pivots: { ...state.pivots, [id]: pivot } };
  }

  function swap(study, state, slotA, slotB) {
    if (slotA === slotB || !owns(state.leaves, slotA) || !owns(state.leaves, slotB)) return state;
    const leafA = state.leaves[slotA];
    const leafB = state.leaves[slotB];
    if (!owns(study.leaves, leafA) || !owns(study.leaves, leafB)) return state;
    return { ...state, leaves: { ...state.leaves, [slotA]: leafB, [slotB]: leafA } };
  }

  function measure(study, state) {
    const byId = new Map(study.arms.map(arm => [arm.id, arm]));
    const results = new Map();

    function weigh(arm) {
      if (results.has(arm.id)) return results.get(arm.id);
      let mass = arm.mass;
      let moment = arm.mass * 50; // A uniform rod carries its own weight at its midpoint.
      for (const load of arm.loads) {
        // A vertical suspension transmits the entire child's weight at this attachment.
        const loadMass = load.arm !== undefined
          ? weigh(byId.get(load.arm)).mass
          : study.leaves[state.leaves[load.leaf]].mass;
        mass += loadMass;
        moment += loadMass * load.at;
      }
      const pivot = state.pivots[arm.id];
      const center = mass ? moment / mass : pivot;
      const torque = (moment - mass * pivot) * arm.span / 100;
      const offset = mass ? torque / mass : 0;
      const angle = Math.atan2(offset, arm.rise) * 180 / Math.PI;
      const result = { mass, center, angle, torque, balanced: Math.abs(angle) <= levelTolerance };
      results.set(arm.id, result);
      return result;
    }

    const entries = study.arms.map(arm => [arm.id, weigh(arm)]);
    const total = entries.length;
    const balanced = entries.filter(([, arm]) => arm.balanced).length;
    return { arms: Object.fromEntries(entries), balanced, total, complete: total > 0 && balanced === total };
  }

  const api = { initial, measure, setPivot, swap };
  globalThis.MobileModel = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})();
