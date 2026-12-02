import assert from 'node:assert/strict'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
const { routes, expanded } = await import(pathToFileURL(resolve(process.argv[2], 'engine.mjs')))
for (const [board, dice, expected] of [
  [[0,1,0,0,0,0],[1,2],['2-1:1 1-0:2']],
  [[1,0,0,0,0,0],[1,6],['1-0:6']],
  [[0,0,0,1,0,0],[1,1],['4-3:1 3-2:1 2-1:1 1-0:1']],
  [[1,0,1,0,0,0],[5,6],['3-0:5 1-0:6','3-0:6 1-0:5']],
]){
  const got=routes(board,expanded(dice)).map(s=>s.map(m=>m.from+'-'+m.to+':'+m.die).join(' ')).sort()
  assert.deepEqual(got,expected)
  console.log(JSON.stringify(board),dice.join(','),got)
}
