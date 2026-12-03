import {readFileSync} from 'node:fs';
import {compile,replay} from './engine.mjs';
import {yards} from './levels.mjs';

try {
  const [file]=process.argv.slice(2);
  if(!file)throw Error('用法：node replay.mjs evidence/final-dispatch.json');
  const record=JSON.parse(readFileSync(file,'utf8'));
  if(record.format!=='sundown-route-v1' || typeof record.actions!=='string' ||
     !Number.isInteger(record.yard) || !yards[record.yard-1])throw Error('动作单格式或院号无效');
  const l=compile(yards[record.yard-1]), result=replay(l,record.actions);
  const turns=result.frames.map((r,i)=>({
    拍:i+1,动作:r.action,位置:String.fromCharCode(65+r.after.p%l.width)+(Math.floor(r.after.p/l.width)+1),
    柱位:r.after.posts.join('/'),本拍影:r.nowShade.join('/')||'—',下拍影:r.nextShade.join('/')||'—',判定:r.kind
  }));
  console.table(turns);
  console.log(l.name+' · '+turns.length+' 拍 · '+result.kind);
  if(result.kind!==record.ending)throw Error('动作单宣称的结局与逐步复算不同');
} catch(error){console.error(error.message);process.exitCode=1;}
