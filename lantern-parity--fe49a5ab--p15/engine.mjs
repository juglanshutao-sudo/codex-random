export function switches(n) {
  return Array.from({length:n*n}, (_,i) => {
    const x=i%n, y=Math.floor(i/n);
    let mask=1<<i;
    if(x>0) mask|=1<<(i-1);
    if(x+1<n) mask|=1<<(i+1);
    if(y>0) mask|=1<<(i-n);
    if(y+1<n) mask|=1<<(i+n);
    return mask;
  });
}
export const bit=(mask,i)=>(mask>>>i)&1;
export function weight(mask) {
  let count=0;
  for(;mask;mask&=mask-1) count++;
  return count;
}
export function apply(columns,presses) {
  return columns.reduce((state,column,i)=>bit(presses,i)?state^column:state,0);
}
// Reduce the augmented matrix over GF(2). Enumerate its small null space
// to choose a shortest witness, breaking ties by the numeric press mask.
export function analyze(columns,delta) {
  const m=columns.length;
  const rows=columns.map((_,r)=>columns.reduce((row,c,i)=>row|(bit(c,r)<<i),bit(delta,r)<<m));
  const pivots=[], free=[];
  for(let c=0;c<m;c++){
    const pos=pivots.length;
    const source=rows.findIndex((r,i)=>i>=pos && bit(r,c));
    if(source<0){free.push(c);continue;}
    [rows[pos],rows[source]]=[rows[source],rows[pos]];
    for(let i=0;i<m;i++) if(i!==pos && bit(rows[i],c)) rows[i]^=rows[pos];
    pivots.push(c);
  }
  if(rows.slice(pivots.length).some(row=>bit(row,m))) return null;
  let best=null;
  for(let assignment=0;assignment<2**free.length;assignment++){
    let mask=free.reduce((v,c,j)=>v|(bit(assignment,j)<<c),0);
    pivots.forEach((c,r)=>{
      const parity=weight(mask&rows[r])%2;
      mask|=(parity^bit(rows[r],m))<<c;
    });
    if(best===null || weight(mask)<weight(best) || (weight(mask)===weight(best)&&mask<best)) best=mask;
  }
  return {mask:best, variations:2**free.length};
}
export function solution(columns,delta) {
  return analyze(columns,delta)?.mask??null;
}
const packed=indices=>indices.reduce((v,i)=>v|(1<<i),0);
const chapters=[
  ['Low Beacon',3,[1,3,4,5,7],[0,7]],
  ['Twin Spires',4,[0,3,4,7,9,10,13,14],[1,6,8,15]],
  ['Northern Crown',5,[0,4,6,8,12,16,18,20,24],[0,3,7,9,11,16,19,21]]
];
export function board(id,seed=1847){
  if(!Number.isInteger(id)||id<0||id>3) throw Error('Unknown chart');
  if(!Number.isInteger(seed)||seed<0||seed>999999) throw Error('Seed must be 0–999999');
  let title,n,target,scramble;
  if(id===3){
    title='Open Sky';n=5;
    let s=(seed^0x19b207)>>>0;
    const next=()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s>>>7};
    target=next();scramble=next();
  }else{
    let stars,presses;[title,n,stars,presses]=chapters[id];
    target=packed(stars);scramble=packed(presses);
  }
  const columns=switches(n);
  let initial=target^apply(columns,scramble);
  if(initial===target) initial^=columns[0];
  return {id,seed,title,n,target,initial,columns};
}
export const coord=(n,i)=>String.fromCharCode(65+i%n)+(1+Math.floor(i/n));
