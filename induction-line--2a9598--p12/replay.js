'use strict';
const fs=require('node:fs'), E=require('./game.js');
function printTape(path) {
  const tape=JSON.parse(fs.readFileSync(path,'utf8'));
  if(tape.format!==1) throw Error('未知局谱版本');
  const end=E.replay(tape.seed,tape.actions), g=E.create(tape.seed);
  console.log('局号',g.seed,'· 开局：'+g.line.map(E.name).join(' → '));
  console.log('开局拒绝：'+g.evidence.filter(e=>!e.yes).map(e=>E.name(e.a)+' → '+E.name(e.b)).join('、'));
  for(const [i,act] of tape.actions.entries()){
    if (act.compare) {
      const pair=act.compare.map(r=>E.rules[r][0]);
      const groups=E.partition(E.possible(g),E.last(g),act.value);
      const names=pool=>pool.map(r=>E.rules[r][0]).join('、') || '无';
      console.log('试出前比较：'+pair.join('、')+'　预测通过：'+names(groups.pass)+'　预测拒绝：'+names(groups.reject));
    }
    E.move(g,act);
    console.log(i+1,g.lastMessage,'剩余候选：'+E.possible(g).map(r=>E.rules[r][0]).join('、'));
  }
  console.log('终态：'+{won:'胜',lost:'败',open:'未完'}[end.status]+'　主线：'+end.line.map(E.name).join(' → '));
}
try {printTape(process.argv[2] || __dirname+'/evidence/win.json');}
catch(error){console.error(error.message);process.exitCode=1;}
