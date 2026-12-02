import {best,count,expanded,play,routes} from './engine.mjs'

// Expected future rolls under optimal solitaire bear-off play. Every
// successor has a strictly lower pip count, so memoized recursion terminates.
const values=new Map()
export const EXACT_LIMIT=3
export function expectedRolls(board) {
  const pieces=count(board)
  if(!pieces) return 0
  if(pieces>EXACT_LIMIT) throw new RangeError('Exact policy covers up to three checkers')
  const key=board.join(',')
  if(values.has(key)) return values.get(key)
  let expectation=1
  for(let a=1;a<=6;a++) for(let b=a;b<=6;b++){
    const path=exactRoute(board,expanded([a,b]))
    expectation+=(a===b?1:2)*expectedRolls(path.reduce(play,board))/36
  }
  values.set(key,expectation)
  return expectation
}
function exactRoute(board,dice) {
  let chosen,minimum=Infinity
  for(const path of routes(board,dice)) {
    const value=expectedRolls(path.reduce(play,board))
    if(value<minimum-1e-12) {chosen=path;minimum=value}
  }
  return chosen
}
export function strategy(board,dice) {
  return count(board)<=EXACT_LIMIT?exactRoute(board,dice):best(board,dice)
}
