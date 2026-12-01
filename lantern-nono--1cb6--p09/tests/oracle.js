const assert = require("node:assert/strict");
const L = require("../logic.js");
const book = require("../puzzles.js");
// Independent oracle: enumerate ternary strings, obtain signatures by regex,
// then assemble candidate rows against column prefixes. Count every solution.
function signature(row) {
  return [...row.matchAll(/1+|2+/g)].map(m => [Number(m[0][0]), m[0].length]);
}
function all(size) {
  return Array.from({length:3**size}, (_,i) => i.toString(3).padStart(size,"0"));
}
function equals(a,b) { return JSON.stringify(a) === JSON.stringify(b); }
for (let n=1;n<=6;n++) {
  const group = new Map();
  for (const s of all(n)) {
    const key = JSON.stringify(signature(s));
    if (!group.has(key)) group.set(key, []);
    group.get(key).push(s);
  }
  for (const [k,expected] of group) {
    assert.deepEqual(L.patterns(n,JSON.parse(k)).map(p=>p.join("")).sort(),expected);
  }
}
console.log("PASS exhaustive ternary-line oracle for lengths 1–6");
for (const puzzle of book) {
  const n=puzzle.rows.length;
  const {lines} = L.layout(puzzle.rows);
  const universe=all(n);
  const pools=lines.map(line => universe.filter(s => equals(signature(s),line.clues)));
  const prefixes=pools.slice(n).map(column => new Set(column.flatMap(s => Array.from({length:n}, (_,i)=>s.slice(0,i+1)))));
  const solutions=[];
  function visit(rows) {
    if (rows.length===n) { solutions.push(rows); return; }
    for (const candidate of pools[rows.length]) {
      const next=[...rows,candidate];
      if (prefixes.every((set,i) => set.has(next.map(r=>r[i]).join("")))) visit(next);
    }
  }
  visit([]);
  assert.deepEqual(solutions,[puzzle.rows]);
  const board=Array(n*n).fill(-1), expected=puzzle.rows.join("").split("").map(Number);
  let moves=0;
  while (!L.complete(lines, board)) {
    const h=L.explain(lines,board);
    assert.equal(h.kind,"forced"); assert.equal(h.value,expected[h.id]);
    assert.ok(h.options.every(row=>row[h.line.ids.indexOf(h.id)]===h.value));
    board[h.id]=h.value; moves++;
  }
  console.log(`PASS ${puzzle.name} ${n}×${n}: 1 exact solution from clues alone, ${moves} individually proven moves from empty`);
}
const forced=L.layout(["11","22"]);
assert.equal(L.explain(forced.lines,[2,-1,-1,-1]).kind,"conflict");
const p0=L.layout(book[0].rows), conflictBoard=Array(25).fill(-1);
conflictBoard[0]=1;
assert.ok(p0.lines.every(line=>L.inspect(line,conflictBoard).length>0));
assert.equal(L.explain(p0.lines,conflictBoard).kind,"chain");
console.log("PASS flags propagated conflict even when all ten individual lines have a candidate");
