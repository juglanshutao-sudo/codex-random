
function block(n,p,r,f){
 if(r===0||r===1||f==="shared"){
   const q=1-p,m=Array(n+1).fill(0);let bin=1;
   for(let k=0;k<=n;k++){m[k]=bin*p**k*q**(n-k)*(1-r);bin=bin*(n-k)/(k+1)}
   m[0]+=r*q;m[n]+=r*p;return m
 }
 const a=p*(1-r)/r,b=(1-p)*(1-r)/r;
 const weights=[1];
 for(let k=0;k<n;k++)weights.push(weights[k]*(n-k)/(k+1)*(a+k)/(b+n-k-1));
 const sum=weights.reduce((a,b)=>a+b);return weights.map(w=>w/sum)
}
function distribution(sizes,p,r,f){let pmf=[1];for(const g of sizes){const m=block(g,p,r,f),o=Array(pmf.length+g).fill(0);pmf.forEach((a,i)=>m.forEach((b,j)=>o[i+j]+=a*b));pmf=o}return pmf}
function solve(C,low,high,p,r,g,empty,excess,f){const rows=[];for(let n=low;n<=high;n++){
 let left=n,sizes=[];for(const gn of (typeof g==='number'?Array(high+1).fill(g):g)){if(left<=0)break;const take=Math.min(gn,left);left-=take;sizes.push(take)}
 const m=distribution(sizes,p,r,f);const loss=m.reduce((a,v,k)=>a+v*(Math.max(0,C-k)*empty+Math.max(0,k-C)*excess),0);
 rows.push({n,sizes,loss,pmf:m,prob_over:m.slice(C+1).reduce((a,b)=>a+b,0)})}
 const best=rows.reduce((a,b)=>a.loss<=b.loss?a:b);return {rows,best}
}

const run=()=>{
 const result={};
 for(const f of ["beta","shared"]){
   const s=solve(40,34,60,.84,.25,5,1,5,f);
   result[f]={best:s.best.n,loss_at_43:s.rows[9].loss,loss_at_44:s.rows[10].loss};
 }
 const orders=[[6,1,1,1,1],[1,1,1,1,6]].map(g=>{
   const s=solve(4,0,10,.6,1,g,1,3,"beta");
   return {groups:g,best:s.best.n,minimum:s.best.loss,full:s.rows.at(-1).loss};
 });
 return {same_moments:result,orders};
};
console.log(JSON.stringify(run(),null,2));
