export const FLOOR_NAMES = ["", "夜前厅", "服装间", "主舞台", "放映间"];
export const CAPACITY = 2;

export function begin(shift) {
  return {
    minute: 0,
    floor: shift.start,
    tickets: shift.people.map(() => ({ boarded: null, arrived: null })),
    last: shift.opening,
  };
}

export function ticketState(shift, state, index) {
  const p = shift.people[index],
    ticket = state.tickets[index];
  if (ticket.arrived !== null) {
    return ticket.arrived - ticket.boarded <= p.ride ? "punctual" : "late";
  }
  if (ticket.boarded !== null)
    return state.minute >= shift.limit ? "stranded" : "aboard";
  if (state.minute >= p.close || state.minute >= shift.limit) return "missed";
  return state.minute < p.release ? "future" : "waiting";
}

export function tally(shift, state) {
  const counts = {
    punctual: 0,
    late: 0,
    missed: 0,
    stranded: 0,
    aboard: 0,
    waiting: 0,
    future: 0,
  };
  for (let i = 0; i < state.tickets.length; i++)
    counts[ticketState(shift, state, i)]++;
  return {
    ...counts,
    score: 100 * counts.punctual + 40 * counts.late,
    over: counts.aboard + counts.waiting + counts.future === 0,
  };
}

export function actions(shift, state) {
  const total = tally(shift, state);
  if (total.over) return [];
  const options = [];
  if (state.floor < 4) options.push("up");
  if (state.floor > 1) options.push("down");
  if (total.aboard < CAPACITY)
    shift.people.forEach((p, i) => {
      if (p.from === state.floor && ticketState(shift, state, i) === "waiting")
        options.push("board-" + p.id);
    });
  return [...options, "wait"];
}

export function advance(shift, prev, action) {
  if (!actions(shift, prev).includes(action))
    throw new Error("本回合不能执行这个动作");
  const state = {
    minute: prev.minute + 1,
    floor: prev.floor + (action === "up" ? 1 : action === "down" ? -1 : 0),
    tickets: prev.tickets.map((ticket) => ({ ...ticket })),
    last: "",
  };
  const notes = [];
  if (action.startsWith("board-")) {
    const i = shift.people.findIndex((p) => "board-" + p.id === action);
    state.tickets[i].boarded = state.minute;
    notes.push(shift.people[i].name + "已上车");
  } else {
    notes.push(
      action === "wait"
        ? "原地等候"
        : "抵达 " + state.floor + "F " + FLOOR_NAMES[state.floor],
    );
  }
  shift.people.forEach((p, i) => {
    const ticket = state.tickets[i];
    if (
      ticket.boarded !== null &&
      ticket.arrived === null &&
      p.to === state.floor
    ) {
      ticket.arrived = state.minute;
      notes.push(
        p.name +
          (state.minute - ticket.boarded <= p.ride
            ? "准时下车 +100"
            : "延误下车 +40"),
      );
    }
    const before = ticketState(shift, prev, i),
      after = ticketState(shift, state, i);
    if (before === "future" && after === "waiting")
      notes.push(p.name + "在 " + p.from + "F 候梯");
    if (before !== "missed" && after === "missed")
      notes.push(p.name + "已离站");
    if (after === "stranded") notes.push(p.name + "未抵达");
  });
  state.last = notes.join(" · ");
  return state;
}

export function replay(shift, route) {
  if (!Array.isArray(route) || route.length > shift.limit)
    throw new Error("班表长度无效");
  const frames = [begin(shift)];
  for (const action of route)
    frames.push(advance(shift, frames.at(-1), action));
  return frames;
}

export function grade(shift, state) {
  const totals = tally(shift, state);
  if (totals.punctual === shift.people.length) return "全员准点";
  if (totals.punctual + totals.late === shift.people.length) return "全员送达";
  if (totals.score > 0) return "部分送达";
  return "错过末班";
}

// An optimistic lower bound: an empty route heads straight to this passenger's target.
// A warning means even that route is too slow. Other passengers can add further delays.
function withinReach(shift, state, i) {
  const p = shift.people[i],
    t = state.tickets[i],
    status = ticketState(shift, state, i);
  if (status === "aboard") {
    return (
      state.minute + Math.abs(state.floor - p.to) <=
      Math.min(shift.limit, t.boarded + p.ride)
    );
  }
  if (status === "waiting" || status === "future") {
    const boardAt =
      Math.max(p.release, state.minute + Math.abs(state.floor - p.from)) + 1;
    return (
      boardAt <= p.close && boardAt + Math.abs(p.from - p.to) <= shift.limit
    );
  }
  return status === "punctual";
}

export function forecast(shift, state, action) {
  const next = advance(shift, state, action),
    effects = [];
  for (const [i, p] of shift.people.entries()) {
    const before = ticketState(shift, state, i),
      after = ticketState(shift, next, i);
    if (
      after === before &&
      ["late", "missed", "punctual", "stranded"].includes(after)
    )
      continue;
    if (after === "punctual") effects.push(p.name + "准时下车");
    else if (after === "late") effects.push(p.name + "延误下车");
    else if (after === "missed") effects.push(p.name + "离站");
    else if (after === "stranded") effects.push(p.name + "收班滞留");
    else if (withinReach(shift, state, i) && !withinReach(shift, next, i)) {
      effects.push(p.name + (after === "aboard" ? "将延误" : "将失约"));
    }
  }
  const boarding = shift.people.find((p) => "board-" + p.id === action);
  const base = boarding
    ? "最晚 " + String(next.minute + boarding.ride).padStart(2, "0") + " 分送达"
    : action === "wait"
      ? "留在 " + next.floor + "F"
      : "抵达 " + next.floor + "F";
  return { minute: next.minute, effects, detail: effects.join("、") || base };
}
