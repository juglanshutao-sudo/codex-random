import {
  analyze,
  after,
  coord,
  NAMES,
  openCount,
  solveEndgame,
  winner,
} from "./engine.js";

const candidates = new WeakMap();
export function ranking(state) {
  if (!candidates.has(state)) candidates.set(state, solveEndgame(state));
  return candidates.get(state);
}
export const notation = (state, move) =>
  coord(state.pieces[state.turn]) +
  " → " +
  coord(move.to) +
  " · seal " +
  coord(move.seal);
export function continuation(start, first) {
  const states = [start],
    moves = [];
  let move = first;
  while (move) {
    const next = after(states.at(-1), move);
    moves.push(move);
    states.push(next);
    move = ranking(next)[0]?.move;
  }
  return { states, moves, winner: winner(states.at(-1)) };
}
const finishedReviews = new WeakMap();
export function debrief(states, moves) {
  const final = states.at(-1);
  if (finishedReviews.has(final)) return finishedReviews.get(final);
  const separation = states.findIndex(
    (state) =>
      !analyze(state).islands.some((region) =>
        state.pieces.every((cell) => region.includes(cell)),
      ),
  );
  const endgame = states.findIndex(
    (state) => openCount(state) <= 8 && winner(state) === null,
  );
  let slip = -1;
  for (let i = endgame; i >= 0 && i < moves.length; i++) {
    const choices = ranking(states[i]),
      actual = moves[i];
    if (
      choices[0]?.value > 0 &&
      choices.find(
        ({ move }) => move.to === actual.to && move.seal === actual.seal,
      )?.value < 0
    ) {
      slip = i;
      break;
    }
  }
  const summary = { separation, endgame, slip };
  finishedReviews.set(final, summary);
  return summary;
}
export function showVariation(dialog, start, actual) {
  const choices = ranking(start);
  if (!choices.length) return;
  const winning = choices.filter((c) => c.value > 0).length;
  dialog(
    "Endgame table",
    '<p id="tableintro"></p><label class="dlg-label" for="candidate">SLIDE AND SEAL</label><select id="candidate"></select><p id="forecast"></p><div class="miniframe" aria-hidden="true"><div class="minix"><span>A</span><span>B</span><span>C</span><span>D</span><span>E</span><span>F</span><span>G</span></div><div class="miniy"><span>1</span><span>2</span><span>3</span><span>4</span><span>5</span><span>6</span><span>7</span></div><div class="mini" id="mini"></div></div><p class="linecaption" id="linecaption" aria-live="polite"></p><div class="linesteps"><button id="lineback">← Back</button><span id="lineat"></span><button id="linenext">Next →</button></div>',
  );
  const el = (id) => document.getElementById(id);
  el("tableintro").textContent =
    NAMES[start.turn] +
    " has " +
    winning +
    " winning " +
    (winning === 1 ? "turn" : "turns") +
    " among " +
    choices.length +
    " legal choices. Explore either outcome with best replies.";
  choices.forEach(({ move, value }, i) => {
    const option = document.createElement("option");
    option.value = i;
    const played = actual && move.to === actual.to && move.seal === actual.seal;
    option.textContent =
      notation(start, move) +
      " · " +
      (value > 0 ? "win" : "loss") +
      (played ? " · played" : "");
    el("candidate").append(option);
  });
  let line, at;
  function paint() {
    const s = line.states[at],
      last = line.moves[at - 1];
    el("mini").replaceChildren();
    for (let i = 0; i < 49; i++) {
      const cell = document.createElement("span"),
        owner = s.pieces.indexOf(i);
      cell.className = s.terrain[i] === "." ? "dry" : "wet";
      if (last?.seal === i) cell.classList.add("flood");
      if (owner !== -1) {
        const token = document.createElement("i");
        token.className = "piece " + (owner === 0 ? "coral" : "tide");
        cell.append(token);
      }
      el("mini").append(cell);
    }
    el("linecaption").textContent = last
      ? NAMES[1 - s.turn] + ": " + notation(line.states[at - 1], last) + "."
      : NAMES[s.turn] + " to move from " + coord(s.pieces[s.turn]) + ".";
    if (winner(s) !== null)
      el("linecaption").textContent += " " + NAMES[s.turn] + " has no slide.";
    el("lineat").textContent = at + " / " + line.moves.length;
    el("lineback").disabled = at === 0;
    el("linenext").disabled = at === line.moves.length;
  }
  function select() {
    line = continuation(start, choices[Number(el("candidate").value)].move);
    at = 0;
    el("forecast").textContent =
      NAMES[line.winner] +
      " wins in " +
      line.moves.length +
      " " +
      (line.moves.length === 1 ? "turn" : "turns") +
      " along this line.";
    paint();
  }
  el("candidate").onchange = select;
  el("lineback").onclick = () => {
    at--;
    paint();
  };
  el("linenext").onclick = () => {
    at++;
    paint();
  };
  select();
}
