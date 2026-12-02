import {readFileSync} from 'node:fs'
import {CROPS,WEATHERS,replay,sum} from './engine.mjs'
try {
  const file=process.argv[2]||'demo.json'
  const {seed,moves}=JSON.parse(readFileSync(file,'utf8'))
  const game=replay(seed,moves)
  console.log('Greenbank charter · seed',seed)
  for(const row of game.history){
    console.log('Season',row.season,WEATHERS[row.weather],row.picks.map(p=>CROPS[p].name).join('/'),
      '| harvest',sum(row.harvest),'| village',row.rations,'| shipped',row.shipped,'| kept',row.kept,'| spoil',row.spoiled)
  }
  console.log('Phase:',game.phase,'· delivered:',game.pledge,'· stock:',game.stock)
} catch(error) { console.error(error.message);process.exitCode=1 }
