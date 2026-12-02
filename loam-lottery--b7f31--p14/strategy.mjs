import {CROPS,climate,harvestFor,sow,settle,start,FINAL_RESERVE} from './engine.mjs'
export function play(seed,policy='outlook') {
  let game=start(seed)
  const moves=[]
  while(game.phase==='plant'){
    const odds=climate(seed,game.season).odds
    let budget=game.stock
    const picks=game.fields.map(field=>{
      let best='fallow', score=-Infinity
      for(const [id,c] of Object.entries(CROPS)){
        if(c.cost>budget||(policy==='rye'&&!['rye','fallow'].includes(id)))continue
        const weights=policy==='blind'?[33,34,33]:odds
        const expected=weights.reduce((n,w,i)=>n+w*harvestFor(field,id,i)/100,0)
        const value=policy==='rye'?(id==='rye'?1:0):expected-c.cost+(game.season<5?0.48*c.soil:0)
        if(value>score){best=id;score=value}
      }
      budget-=CROPS[best].cost
      return best
    })
    game=sow(game,picks)
    let shipped=null
    if(game.phase==='store'){
      shipped=Math.max(0,game.stock-(game.season===5?FINAL_RESERVE:9))
      game=settle(game,shipped)
    }
    moves.push({picks,shipped})
  }
  return {game,moves}
}
