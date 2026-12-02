const fs=require('node:fs');
const {replay}=require('./game.js');
for(const file of process.argv.slice(2)){
  const log=JSON.parse(fs.readFileSync(file,'utf8'));
  const result=replay(log);
  console.log(file,'| order',log.order.join('-'),'| starting seal',log.seal);
  for(const row of result.rows){
    const events=row.payout.map(p=>p.kind+'('+p.value+') '+p.owner+'+'+p.amount).join(', ');
    const rack=row.rack?row.rack.owner+' hangs '+row.value+' predicts '+row.rack.guess:'empty';
    console.log(`R${row.round} plate=${row.value} A=${row.a} B=${row.b} winner=${row.winner} action=${row.action} | ${events||'no payment'} | rack=${rack} | seal=${row.seal} | score=${row.score.A}:${row.score.B}`);
  }
}
