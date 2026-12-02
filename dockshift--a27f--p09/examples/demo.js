const fs=require('node:fs'),D=require('../engine'),yards=require('../levels');
const results=yards.map((yard,i)=>{
  const b=D.parse(yard.rows), start=process.hrtime.bigint(), proof=D.solve(b);
  const runtimeMs=Number(process.hrtime.bigint()-start)/1e6,run=D.replay(b,proof.route);
  if(!run.won || run.pushes!==proof.pushes)throw Error('Bad certificate for shift '+(i+1));
  const noGate=D.parse(yard.rows.map(row=>row.replaceAll('!','.'))),ordinary=D.solve(noGate);
  return {shift:i+1,name:yard.name,certificate:{format:'dockshift-1',shift:i+1,route:proof.route},
    route:proof.route,pushes:proof.pushes,steps:proof.steps,explored:proof.explored,runtimeMs:Number(runtimeMs.toFixed(3)),
    withGatesRemoved:{pushes:ordinary.pushes,steps:ordinary.steps},verified:run.won};
});
if(process.argv[2]==='--certificate') {
  const stage=Number(process.argv[3]);
  if(!results[stage-1])throw Error('Shift must be 1–8');
  console.log(JSON.stringify(results[stage-1].certificate,null,2));
} else if(process.argv[2]==='--check'){
  const cert=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
  if(cert.format!=='dockshift-1'||!Number.isInteger(cert.shift)||!yards[cert.shift-1])throw Error('Unknown certificate');
  console.log(JSON.stringify(D.replay(D.parse(yards[cert.shift-1].rows),cert.route),null,2));
} else console.log(JSON.stringify(results,null,2));
