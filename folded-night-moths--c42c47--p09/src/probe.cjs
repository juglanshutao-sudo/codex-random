const assert=require('assert/strict'),crypto=require('crypto'),p=require('./press.js');
const w=240,h=160,dots=[[.27,.5]],seed=391,rows=[];
const sum=a=>a.reduce((s,n)=>s+n,0),digest=a=>crypto.createHash('sha256').update(Buffer.from(a.buffer)).digest('hex');
const base=p.render(dots,0,seed,w,h);let last=-1;
for(const pressure of [0,.25,.5,.75,1]){
  const field=p.render(dots,pressure,seed,w,h);
  let transfer=0,empty=0,wet=0;
  for(let y=0;y<h;y++)for(let x=0;x<w/2;x++){
    const from=y*w+x,to=y*w+w-1-x;
    assert.equal(field[from]+field[to],base[from]);
    if(base[from]){wet++;if(!field[to])empty++}
    transfer+=field[to];
  }
  assert(transfer>=last);last=transfer;
  assert.equal(digest(field),digest(p.render(dots,pressure,seed,w,h)));
  rows.push({pressure,total:sum(field),transfer,wet,empty,sha256:digest(field)});
}
assert.equal(rows[0].transfer,0);assert(rows[2].empty>0);
const angles=[-12,0,12].map(angle=>{
  const src=p.toSheet(-50,8,angle,w,h),dest=p.toSheet(50,8,angle,w,h);
  const recovered=p.fromSheet(...src,angle,w,h);
  assert(Math.abs(recovered[0]+50)<1e-9&&Math.abs(recovered[1]-8)<1e-9);
  return {angle,src,dest};
});
console.log(JSON.stringify({seed,dots,size:[w,h],rows,angles},null,2));
