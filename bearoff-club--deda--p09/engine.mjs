export const count = b => b.reduce((sum,n)=>sum+n,0)
export const pips = b => b.reduce((sum,n,i)=>sum+n*(i+1),0)
export function play(board, move) {
  const next = board.slice()
  next[move.from-1]--
  if(move.to) next[move.to-1]++
  return next
}
export function routes(board, dice) {
  const finished=[]
  function search(b, left, path) {
    const highest=b.findLastIndex(n=>n>0)+1
    let advanced=false
    for(const die of new Set(left)) {
      for(let from=1;from<=highest;from++) {
        if(!b[from-1] || (die>from && from!==highest)) continue
        const move={die,from,to:Math.max(0,from-die)}
        const remaining=left.slice()
        remaining.splice(remaining.indexOf(die),1)
        advanced=true
        search(play(b,move),remaining,[...path,move])
      }
    }
    if(!advanced) finished.push(path)
  }
  search(board,dice,[])
  const length=finished.reduce((max,p)=>Math.max(max,p.length),0)
  const maximal=finished.filter(p=>p.length===length)
  if(length!==1 || dice.length!==2) return maximal
  const higher=Math.max(...maximal.map(p=>p[0].die))
  return maximal.filter(p=>p[0].die===higher)
}
export function merit(b) {
  const last=b.findLastIndex(n=>n>0)
  if(last<0) return 0
  const holes=b.slice(0,last).filter(n=>n===0).length
  return pips(b)+count(b)*2+holes*.75+b.reduce((s,n)=>s+Math.max(0,n-2)**2*.35,0)
}
export function best(board,dice,evaluate=merit) {
  let chosen, score=Infinity
  for(const path of routes(board,dice)) {
    const candidate=evaluate(path.reduce(play,board))
    if(candidate<score) {score=candidate;chosen=path}
  }
  return chosen
}
export const expanded=([a,b])=>a===b?[a,a,a,a]:[a,b]
