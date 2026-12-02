import {play} from './strategy.mjs'
import {sum} from './engine.mjs'
console.log('seed,policy,ending,seasons,harvest,delivered,kept')
for(let seed=1;seed<=100;seed++)for(const policy of ['outlook','blind','rye']){
  const {game:g}=play(seed,policy)
  console.log([seed,policy,g.phase,g.history.length,sum(g.history.flatMap(x=>x.harvest)),g.pledge,g.stock].join(','))
}
