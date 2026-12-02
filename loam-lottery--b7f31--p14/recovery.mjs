import {advance, start, validPicks} from './engine.mjs'

export function initialDraft(stock) {
  return stock>=4?['rye','millet','bean']:['fallow','fallow','fallow']
}

// Old saves use the same move protocol. Derive all resources again from legal moves.
export function recover(saved) {
  let game=start(saved.seed)
  if (!Array.isArray(saved.moves)) throw Error('Invalid move list.')
  const moves=[]
  let warning=''
  for (const move of saved.moves) {
    try {
      game=advance(game,move)
      moves.push(move)
    } catch {
      warning='Recovered '+moves.length+' valid season records. The damaged season was discarded.'
      break
    }
  }
  const draft=validPicks(saved.draft)&&!warning?saved.draft:initialDraft(game.stock)
  if (!validPicks(saved.draft)&&!warning) warning='Your recorded seasons were restored. The invalid planting draft was reset.'
  const shipment=game.phase==='store'&&Number.isInteger(saved.shipment)&&saved.shipment>=0&&saved.shipment<=game.stock
    ? saved.shipment : Math.max(0,game.stock-(game.season===5?5:9))
  return {game,moves,draft,shipment,warning}
}
