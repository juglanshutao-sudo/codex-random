export const CROPS = {
  rye:    {name:'Rye',    base:[7, 10, 3], soil:-2, cost:2, color:'#bc963f'},
  millet: {name:'Millet', base:[10, 5, 2], soil:-1, cost:1, color:'#bd784a'},
  bean:   {name:'Beans',  base:[2, 4, 9],  soil:2, cost:1, color:'#7c8b56'},
  fallow: {name:'Fallow', base:[0, 0, 0],  soil:3, cost:0, color:'#a69f80'}
}
export const NAMES=['Highbank','Middle Acre','Low Meadow']
export const WEATHERS=['Dry','Mild','Wet']
export const RATIONS=[9,10,11,10,12,12]
export const CAP=16, TARGET=49, FINAL_RESERVE=5
export const sum = xs => xs.reduce((a,b)=>a+b,0)
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))

// Two independent draws per season. Replaying a seed never depends on input timing.
export function climate(seed, season) {
  function draw(lane) {
    let n=(seed ^ Math.imul(season+1,0x9e3779b9) ^ Math.imul(lane,0x165667b1))>>>0
    n=Math.imul(n^(n>>>16),0x7feb352d)
    n=Math.imul(n^(n>>>15),0x846ca68b)
    return ((n^(n>>>16))>>>0)/2**32
  }
  const outlooks=[[68,22,10],[20,62,18],[12,24,64],[38,24,38],[27,44,29]]
  const odds=outlooks[Math.floor(draw(1)*outlooks.length)]
  const roll=draw(2)*100
  return {odds, weather:roll<odds[0]?0:roll<odds[0]+odds[1]?1:2}
}
export function start(seed) {
  if(!Number.isInteger(seed)||seed<0||seed>0xffffffff) throw Error('Seed must be a 32-bit unsigned integer.')
  return {seed,season:0,stock:10,pledge:0,phase:'plant',fields:[
    {soil:4,last:'bean'},{soil:3,last:'rye'},{soil:5,last:'millet'}
  ],history:[]}
}
export function harvestFor(field,crop,weather) {
  if(crop==='fallow')return 0
  const rotation=field.last===crop?-3:field.last==='bean'&&crop!=='bean'?2:0
  return Math.max(0,CROPS[crop].base[weather]+Math.floor((field.soil-3)/2)+rotation)
}
export function validPicks(picks) {
  return Array.isArray(picks) && picks.length === 3 &&
    [0,1,2].every(i => typeof picks[i] === 'string' && Object.hasOwn(CROPS,picks[i]))
}
// The same valley-wide weather applies to all three fields in each scenario.
export function outlookFor(game,picks) {
  if(game.phase!=='plant'||!validPicks(picks)) throw Error('Invalid planting plan.')
  const cost=sum(picks.map(p=>CROPS[p].cost))
  return WEATHERS.map((_,weather)=>{
    const harvest=sum(game.fields.map((field,i)=>harvestFor(field,picks[i],weather)))
    return {harvest,balance:game.stock-cost+harvest-RATIONS[game.season]}
  })
}
export function sow(game,picks) {
  if(game.phase!=='plant'||!validPicks(picks)) throw Error('Choose a crop for all three fields during planting.')
  const cost=sum(picks.map(p=>CROPS[p].cost))
  if(cost>game.stock)throw Error('The seed bill exceeds the grain in store.')
  const {odds,weather}=climate(game.seed,game.season)
  const harvest=game.fields.map((f,i)=>harvestFor(f,picks[i],weather))
  const stock=game.stock-cost+sum(harvest)-RATIONS[game.season]
  const fields=game.fields.map((f,i)=>({soil:clamp(f.soil+CROPS[picks[i]].soil-(f.last===picks[i]&&picks[i]!=='fallow'?1:0),0,8),last:picks[i]}))
  const report={season:game.season+1,opening:game.stock,picks:[...picks],before:game.fields.map(f=>({...f})),fields,odds,weather,cost,harvest,rations:RATIONS[game.season],balance:stock}
  if(stock<0)return {...game,fields,stock:0,phase:'shortage',history:[...game.history,{...report,shipped:0,spoiled:0,kept:0}]}
  return {...game,fields,phase:'store',stock,pending:report}
}
export function settle(game,shipped) {
  if(game.phase!=='store'||!Number.isInteger(shipped)||shipped<0||shipped>game.stock)throw Error('Shipment must fit the available grain.')
  const kept=Math.min(CAP,game.stock-shipped)
  const pledge=game.pledge+shipped
  const history=[...game.history,{...game.pending,shipped,kept,spoiled:game.stock-shipped-kept}]
  const season=game.season+1
  const phase=season<6?'plant':pledge>=TARGET&&kept>=FINAL_RESERVE?'won':'missed'
  const {pending,...rest}=game
  return {...rest,fields:game.fields,season,phase,stock:kept,pledge,history}
}
export function advance(game,move) {
  if(!move || typeof move!=='object' || Array.isArray(move)) throw Error('Invalid season record.')
  const harvested=sow(game,move.picks)
  return move.shipped===null?harvested:settle(harvested,move.shipped)
}
export function replay(seed,moves) {
  if(!Array.isArray(moves)||moves.length>6)throw Error('Invalid season record.')
  let game=start(seed)
  for(const move of moves)game=advance(game,move)
  return game
}
