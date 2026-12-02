/* Universe Patch — offline DMX address planning. */
const Patch = (() => {
  const LIMIT = 512;
  const clone = value => JSON.parse(JSON.stringify(value));
  const end = e => e.start + e.size - 1;
  const int = (v, a, b) => Number.isInteger(v) && v >= a && v <= b;
  const string = (v, limit) => typeof v === 'string' && v.trim().length > 0 && v.length <= limit;

  function validate(p) {
    if (!p || p.version !== 1 || !string(p.name, 120) || !int(p.universes, 1, 64) ||
        !Array.isArray(p.entries) || p.entries.length > 2048) {
      throw Error('Expected a version 1 project with a name, 1–64 universes and up to 2048 entries.');
    }
    const ids = new Set();
    for (const [index, e] of p.entries.entries()) {
      if (!e || !['fixture', 'reserve'].includes(e.kind) || !string(e.id, 60) ||
          e.id !== e.id.trim() || !string(e.label, 160) || !string(e.location, 160)) {
        throw Error('Invalid record ' + (index + 1) + '. Enter a unique ID, mode or purpose, and position.');
      }
      if (ids.has(e.id)) throw Error('Duplicate ID: ' + e.id);
      ids.add(e.id);
      if (!int(e.universe, 1, p.universes) || !int(e.size, 1, LIMIT) ||
          (e.start !== null && (!int(e.start, 1, LIMIT) || end(e) > LIMIT))) {
        throw Error(e.id + ': the entire footprint must fit inside channels 1–512 in its universe.');
      }
      if (typeof e.fixed !== 'boolean' || (e.fixed && e.start === null) ||
          (e.kind === 'reserve' && !e.fixed)) {
        throw Error(e.id + ': a reservation or fixed fixture needs a fixed starting address.');
      }
    }
    return p;
  }

  function slots(entries, universe) {
    const board = Array.from({length: LIMIT}, () => []);
    for (const e of entries) {
      if (e.universe === universe && e.start !== null) {
        for (let i = e.start - 1; i < end(e); i++) board[i].push(e);
      }
    }
    return board;
  }

  function collisions(board, universe) {
    const issues = [];
    for (let i = 0; i < LIMIT; i++) {
      const owners = board[i];
      if (owners.length < 2) continue;
      const last = issues.at(-1);
      if (last && last.end === i && last.ids.length === owners.length &&
          owners.every((e, j) => e.id === last.ids[j])) {
        last.end = i + 1;
      } else {
        issues.push({universe, start: i + 1, end: i + 1, ids: owners.map(e => e.id)});
      }
    }
    return issues;
  }

  function inspect(p) {
    validate(p);
    const issues = [];
    for (const u of new Set(p.entries.map(e => e.universe))) {
      issues.push(...collisions(slots(p.entries, u), u));
    }
    return {issues, pending: p.entries.filter(e => e.start === null).map(e => e.id)};
  }

  function freeRuns(board) {
    const runs = [];
    for (let i = 0; i < LIMIT; i++) {
      if (board[i].length) continue;
      const begin = i;
      while (i + 1 < LIMIT && !board[i + 1].length) i++;
      runs.push({start: begin + 1, size: i - begin + 1});
    }
    return runs;
  }

  function propose(current) {
    validate(current);
    const project = clone(current);
    const moves = [];
    for (const universe of new Set(project.entries.map(e => e.universe))) {
      const entries = project.entries.filter(e => e.universe === universe);
      const board = slots(entries.filter(e => e.fixed), universe);
      const blocked = collisions(board, universe);
      if (blocked.length) {
        const c = blocked[0];
        const error = Error('Fixed overlap in U' + universe + ' at ' + c.start + '–' + c.end + ': ' + c.ids.join(', ') + '. Edit the fixed records first.');
        error.recordIds = c.ids;
        throw error;
      }
      const need = [];
      function occupy(e) {
        for (let i = e.start - 1; i < end(e); i++) board[i].push(e);
      }
      for (const e of entries.filter(e => !e.fixed)) {
        if (e.start !== null && board.slice(e.start - 1, end(e)).every(cell => !cell.length)) occupy(e);
        else need.push(e);
      }
      for (const e of need) {
        const runs = freeRuns(board);
        const run = runs.find(r => r.size >= e.size);
        if (!run) {
          const largest = Math.max(0, ...runs.map(r => r.size));
          throw Error(e.id + ' needs ' + e.size + ' consecutive channels in U' + universe +
            '. Largest remaining gap: ' + largest + '. First-fit found no plan; the project is unchanged.');
        }
        moves.push({id: e.id, universe, old: e.start, start: run.start, end: run.start + e.size - 1});
        e.start = run.start;
        occupy(e);
      }
    }
    return {project, moves};
  }

  function handoff(p) {
    const {issues, pending} = inspect(p);
    if (issues.length || pending.length || !p.entries.length) {
      throw Error('Resolve overlaps and pending addresses, and add at least one record before handoff.');
    }
    return [...p.entries].sort((a, b) => a.universe - b.universe || a.start - b.start);
  }

  function csv(p) {
    const rows = [['Production', 'Universe', 'Start', 'End', 'Footprint', 'ID', 'Type', 'Mode or purpose', 'Position', 'Fixed']];
    for (const e of handoff(p)) {
      rows.push([p.name, e.universe, e.start, end(e), e.size, e.id, e.kind, e.label, e.location, e.fixed ? 'yes' : 'no']);
    }
    function field(value) {
      let s = String(value);
      // Spreadsheet programs may execute formula-looking text even when quoted.
      if (/^\s*[=+@-]/.test(s) || /^[\t\r\n]/.test(s)) s = "'" + s;
      return '"' + s.replaceAll('"', '""') + '"';
    }
    return '\uFEFF' + rows.map(r => r.map(field).join(',')).join('\r\n') + '\r\n';
  }
  return {LIMIT, clone, end, validate, slots, collisions, inspect, freeRuns, propose, handoff, csv};
})();
if (typeof module !== 'undefined') module.exports = Patch;
