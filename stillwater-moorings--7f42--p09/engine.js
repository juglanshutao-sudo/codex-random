/* The harbor's deterministic state machine. Browser script and offline Node import. */
const Tides = (() => {
  const vectors = { N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0] };
  const reverse = { N: "S", E: "W", S: "N", W: "E" };
  const arrows = { "^": "N", ">": "E", v: "S", "<": "W" };
  const actions = ["N", "E", "S", "W", "H"];
  function chart(rows) {
    const width = rows[0].length,
      cells = rows.join(""),
      letters = [];
    if (
      !rows.every((row) => row.length === width) ||
      /[^.#SDM*^>v<]/.test(cells) ||
      [...cells].filter((c) => c === "S").length !== 1 ||
      [...cells].filter((c) => c === "D").length !== 1
    )
      throw Error("Invalid harbor");
    for (let i = 0; i < cells.length; i++)
      if (cells[i] === "*") letters.push(i);
    if (letters.length < 1 || letters.length > 8)
      throw Error("Harbors require one to eight letters");
    return {
      width,
      height: rows.length,
      cells,
      start: cells.indexOf("S"),
      dock: cells.indexOf("D"),
      letters,
      all: (1 << letters.length) - 1,
    };
  }
  function initial(c) {
    return { p: c.start, tide: 0, mail: 0 };
  }
  function won(c, s) {
    return s.p === c.dock && s.mail === c.all;
  }
  function adjacent(c, p, d) {
    const [dx, dy] = vectors[d],
      x = (p % c.width) + dx,
      y = Math.floor(p / c.width) + dy;
    if (
      x < 0 ||
      x >= c.width ||
      y < 0 ||
      y >= c.height ||
      c.cells[y * c.width + x] === "#"
    )
      return -1;
    return y * c.width + x;
  }
  function flow(tile, tide) {
    const d = arrows[tile];
    return tide && d ? reverse[d] : d;
  }
  function step(c, s, a, options = {}) {
    if (won(c, s) || !actions.includes(a)) return null;
    const wait = a === "H";
    if (wait && (options.noWait || !"SM".includes(c.cells[s.p]))) return null;
    const entry = wait ? s.p : adjacent(c, s.p, a);
    if (entry < 0) return null;
    const drift = options.still ? null : flow(c.cells[entry], s.tide);
    const landing = drift ? adjacent(c, entry, drift) : -1;
    const p = landing >= 0 ? landing : entry,
      index = c.letters.indexOf(p);
    return {
      p,
      tide: 1 - s.tide,
      mail: s.mail | (index < 0 ? 0 : 1 << index),
      entry,
      drift,
      pushed: landing >= 0,
    };
  }
  function key(s) {
    return s.p + "/" + s.tide + "/" + s.mail;
  }
  function search(c, start = initial(c), options = {}) {
    const frontier = [start],
      parent = [-1],
      via = [""],
      seen = new Set([key(start)]);
    for (let i = 0; i < frontier.length; i++) {
      const s = frontier[i];
      if (won(c, s)) {
        const route = [];
        for (let j = i; parent[j] >= 0; j = parent[j]) route.push(via[j]);
        return { route: route.reverse().join(""), examined: i + 1 };
      }
      for (const a of actions) {
        const t = step(c, s, a, options);
        if (!t || seen.has(key(t))) continue;
        seen.add(key(t));
        frontier.push(t);
        parent.push(i);
        via.push(a);
      }
    }
    return { route: null, examined: frontier.length };
  }
  return { chart, initial, won, flow, step, search, key, actions };
})();
if (typeof module !== "undefined") module.exports = Tides;
