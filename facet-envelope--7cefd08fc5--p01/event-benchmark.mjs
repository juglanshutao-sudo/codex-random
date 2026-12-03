import {performance} from 'node:perf_hooks';
import {readFileSync} from 'node:fs';
import {sweep,gridSweep} from './model.mjs';

const cases=[['square',.1,4.1],['split',.5,1.7]];
const results=[];
for(const [name,low,high] of cases){
  const rows=JSON.parse(readFileSync(new URL('./examples/'+name+'.json',import.meta.url)));
  for(const steps of [2,48]) for(const [method,fn] of [['grid',gridSweep],['interval',sweep]]){
    fn(rows,'Diagonal',low,high,steps);
    const times=[];
    for(let i=0;i<15;i++){
      const start=performance.now();fn(rows,'Diagonal',low,high,steps);
      times.push(performance.now()-start);
    }
    const result=fn(rows,'Diagonal',low,high,steps);
    results.push({name,low,high,steps,method,median_ms:[...times].sort((a,b)=>a-b)[7],times,
      brackets:result.brackets});
  }
}
console.log(JSON.stringify(results,null,2));
