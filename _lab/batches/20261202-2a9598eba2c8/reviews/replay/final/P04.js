const P=require(process.cwd()+'/phase.js');
const wrap=d=>((d+128)%256+256)%256-128;
for(const seed of [1,7,33,413,9001]){
 const d=P.scene({width:72,height:35,amplitude:103,seed});
 const z=Array(d.truth.length).fill(0);z[0]=d.wrapped[0];
 for(let x=0;x<d.width;x++){
  if(x>0)z[x]=z[x-1]+wrap(d.wrapped[x]-d.wrapped[x-1]);
  for(let y=1;y<d.height;y++){
   const i=y*d.width+x;
   z[i]=z[i-d.width]+wrap(d.wrapped[i]-d.wrapped[i-d.width]);
  }
 }
 const tree=P.forest(d,'column');
 if(z.some((v,i)=>v!==tree.estimate[i]))throw Error('column tree disagrees');
 const bad=z.filter((v,i)=>v-d.truth[i]!==z[0]-d.truth[0]).length;
 console.log('seed',seed,'column wrong',bad,'of',z.length);
}
let bins=[0,0,0];
for(let seed=0;seed<4096;seed++){
 const d=P.scene({width:8,height:8,seed,amplitude:1});
 bins[d.truth[27]-d.clean[27]+1]++;
}
console.log('noise histogram',bins)
