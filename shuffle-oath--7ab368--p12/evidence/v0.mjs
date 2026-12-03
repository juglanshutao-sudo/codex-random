// A finite model before the UI. Each packet is a queue with its top at 0.
let leaves=0, broken=0
for (let k=2;k<=4;k++) {
  const size=2*k
  for (let cut=0;cut<size;cut++) for (let split=0;split<=size;split++) {
    const deck=Array.from({length:size},(_,i)=>(i+cut)%size)
    const a=deck.slice(0,split).reverse(), b=deck.slice(split)
    function visit(i,j,out) {
      if (i+j===size) {
        leaves++
        if (Array.from({length:2},(_,n)=>new Set(out.slice(n*k,n*k+k).map(v=>v%k)).size).includes(k-1)
         || [0,1].some(n=>new Set(out.slice(n*k,n*k+k).map(v=>v%k)).size!==k)) broken++
        return
      }
      if (i<a.length) visit(i+1,j,[...out,a[i]])
      if (j<b.length) visit(i,j+1,[...out,b[j]])
    }
    visit(0,0,[])
  }
}
console.log(JSON.stringify({k:[2,3,4],cycles:2,legalShuffles:leaves,broken}))
if (broken) process.exit(1)
