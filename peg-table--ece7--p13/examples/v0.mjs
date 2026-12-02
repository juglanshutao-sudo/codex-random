// Complete enumeration of the eight-card practice deal. Tie order is columns 1…4.
import { start, endgame, face, finishGreedy, legal, play } from '../engine.mjs'
const root = start(endgame())
let paths = 0,
  best = null
function visit(s) {
  if (!s.left) {
    paths++
    if (!best || s.score > best.score) best = s
    return
  }
  for (const col of legal(s)) visit(play(s, col))
}
visit(root)
function result(s) {
  return {
    columns: s.log.map((e) => e.col + 1),
    score: s.score,
    ledger: s.log.map((e) => ({
      card: face(e.card),
      count: e.count,
      awards: e.awards,
      score: e.score,
    })),
  }
}
console.log(
  JSON.stringify(
    {
      cards: root.columns.map((c) => c.map(face)),
      completePaths: paths,
      greedy: result(finishGreedy(root)),
      optimal: result(best),
    },
    null,
    2,
  ),
)
