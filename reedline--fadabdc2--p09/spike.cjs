const e = require('./engine.js');
const studies = require('./positions.js').filter(x => x.light);
for (const s of studies) {
  const b = e.position(s.light, s.dark);
  const options = e.moves(b,1).filter(m => e.name(m.to) === "e3");
  const lines = e.turns(b,1);
  const clears = lines.filter(t => !t.board.includes(-1));
  if (options.length !== 2 || clears.length !== 1) throw Error("study distinction failed");
  console.log(s.title+" | "+options.map(m=>m.mode+" takes "+m.taken.map(e.name)).join(" / ")
    +" | "+lines.length+" legal turns | sole one-turn clear: "+clears[0].steps.map(e.notation).join(" "));
}
