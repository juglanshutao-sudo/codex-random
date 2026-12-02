const E=require('../engine.js');
function publicOffer(day,lot,trader,share){
  const immediate=Math.min(lot.qty,Math.max(0,lot.demand-trader.stock.length));
  const value=immediate*E.price(lot.fish,0,lot.market)+(lot.qty-immediate)*(day===E.DAYS ? 1 : E.price(lot.fish,1,0));
  return trader.stock.length+lot.qty>E.CAPACITY ? 0 : Math.min(trader.cash,Math.floor(value*share));
}
const results=[];
for(const share of [0,.55,.72,.80,1]){
  let wins=0,losses=0,draws=0,net=0,firstWin=null,firstLoss=null;
  for(let i=0;i<256;i++){
    const seed='Quay '+i,s=E.create(seed);
    while(s.phase!=='over'){
      E.seal(s,publicOffer(s.day,s.lot,s.player,share));
      E.close(s,Math.min(s.player.stock.length,s.lot.demand));
    }
    const example={seed,profit:s.player.cash-E.CAPITAL,rival:s.rival.cash-E.CAPITAL,actions:E.pack(s).actions};
    if(s.player.cash>s.rival.cash){wins++;firstWin??=example;}else if(s.player.cash<s.rival.cash){losses++;firstLoss??=example;}else draws++;
    net+=example.profit;
  }
  results.push({share,wins,losses,draws,average_profit:net/256,...(share===.72?{firstWin,firstLoss}:{})});
}
console.log(JSON.stringify(results,null,2));
