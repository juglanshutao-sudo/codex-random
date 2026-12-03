'use strict';
const S=require('../engine'),strategy=require('../strategy');
for(const plot of S.plots){
  const score=S.search(plot).path;
  for(let beat=1;beat<=plot.limit;beat++){
    const report=strategy.compare(plot,score,beat);
    for(const [index,pair] of report.pairs.entries()){
      console.log(JSON.stringify({plot:plot.id,beat,before:report.before,pair,
        detail:strategy.inspect(plot,report,index)}));
    }
  }
}
