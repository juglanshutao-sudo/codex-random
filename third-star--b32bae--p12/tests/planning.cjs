const assert=require('node:assert/strict');
const Plan=require('../planning.js');
const S=require('../geometry.js');
const rows=[];
const trials=[
 ['C standard',[75,15],1,'separate',58],
 ['C boundary',[75,15],30,'touch',45],
 ['C shared',[75,15],31,'overlap',45],
 ['D same',[45,45],1,'overlap',45],
 ['D exact reading',[45,45],0,'touch',45],
 ['E precise',[46,44],.5,'separate',1],
 ['E boundary',[46,44],1,'touch',45],
 ['E loose',[46,44],2,'overlap',45],
 ['limit at zenith',[90,89],8,'overlap',86],
 ['no second site',[90],5,'unavailable',null]
];
for(const [name,p,t,kind,sample] of trials){
 const result=Plan.compare(p,t);
 assert.equal(result.kind,kind,name);
 if(kind==='separate') assert.equal(result.clearance,sample);
 if(result.witness!==undefined) {
   assert.equal(result.witness,sample);
   assert.ok(p.every(h=>S.keep(h-result.witness,t)));
 }
 for(const [low,high] of result.bands) assert.ok(low>=-90 && high<=90);
 rows.push({name,predictions:p,tolerance:t,...result});
}
console.log(JSON.stringify(rows,null,2));
