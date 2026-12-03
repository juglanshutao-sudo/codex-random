/* All endpoints are integer percentages. Reduced fractions group simultaneous events exactly. */
(function(root) {
  const motifs = [
    {name:'折潮', english:'Fold tide', lines:[[3,74],[13,39],[21,89],[32,8],[41,68],[56,98],[64,17],[79,51],[88,4],[97,30]]},
    {name:'双岬', english:'Twin capes', lines:[[2,47],[12,62],[23,80],[33,98],[53,2],[67,18],[84,35],[98,51]]},
    {name:'子午', english:'Meridian', lines:[[3,92],[16,78],[29,65],[42,52],[55,39],[68,26],[81,13],[94,0]]}
  ];
  const palettes = [
    {name:'朱砂与靛',colors:['#d64b29','#243d76','#db9a3e']},
    {name:'林间孔雀',colors:['#198070','#302d56','#af8254']},
    {name:'紫铜暮色',colors:['#804968','#b45837','#4c6574']}
  ];
  const y = (line,x) => line[0]+(line[1]-line[0])*x;
  function validateLines(lines) {
    if (!Array.isArray(lines) || lines.length<2 || lines.length>16) throw Error('线束需要 2 至 16 根线段。');
    if (lines.some(l=>!Array.isArray(l)||l.length!==2||l.some(v=>!Number.isInteger(v)||v<0||v>100))) throw Error('每个端点必须是 0 至 100 的整数。');
    if (new Set(lines.map(l=>l.join(','))).size!==lines.length) throw Error('有两根完全重合的线段，请移动一个端点。');
    return lines.map(l=>[...l]);
  }
  function gcd(a,b) { return b ? gcd(b,a%b) : a; }
  function analyze(raw) {
    const lines=validateLines(raw), groups=new Map();
    lines.forEach(([a,b],i)=>lines.slice(i+1).forEach(([c,d],j)=>{
      let num=c-a, den=(b-a)-(d-c);
      if(den<0){num=-num;den=-den;}
      if(num<=0||num>=den) return;
      const factor=gcd(num,den), key=(num/factor)+'/'+(den/factor);
      if (!groups.has(key)) groups.set(key,{x:num/den,at:key,pairs:[]});
      groups.get(key).pairs.push([i,i+j+1]);
    }));
    const events=[...groups.values()].sort((a,b)=>a.x-b.x);
    const breaks=[0,...events.map(e=>e.x),1];
    const slabs=breaks.slice(1).map((b,i)=>{
      const a=breaks[i],mid=(a+b)/2;
      const order=lines.map((_,k)=>k).sort((i,j)=>y(lines[i],mid)-y(lines[j],mid));
      return {a,b,order};
    });
    return {events,slabs,lines};
  }
  function crossingSites(analysis,eventIndex) {
    const event=analysis.events[eventIndex];
    if(!event) return [];
    // Same scan fraction for all pairs: an integer numerator identifies a physical height.
    const [num,den]=event.at.split('/').map(Number);
    const heights=new Map();
    for(const pair of event.pairs){
      const [a,b]=analysis.lines[pair[0]];
      const key=a*den+(b-a)*num;
      if(!heights.has(key))heights.set(key,{height:key/den,pairs:[],members:new Set()});
      const site=heights.get(key);
      site.pairs.push(pair);
      pair.forEach(i=>site.members.add(i));
    }
    return [...heights.values()].sort((a,b)=>a.height-b.height).map(site=>({
      height:site.height,pairs:site.pairs,
      before:analysis.slabs[eventIndex].order.filter(i=>site.members.has(i)),
      after:analysis.slabs[eventIndex+1].order.filter(i=>site.members.has(i))
    }));
  }
  const lineLabel=i=>String.fromCharCode(65+i);
  function validateWork(w) {
    if(!w||typeof w.title!=='string'||!w.title.trim()||w.title.length>40||/[\u0000-\u001f\u007f]/u.test(w.title)) throw Error('作品名称需为 1 至 40 个字符。');
    if(!Array.isArray(w.inks)||w.inks.length!==3||w.inks.some(c=>typeof c!=='string'||!/^#[0-9a-f]{6}$/i.test(c))) throw Error('需要三种六位十六进制印色。');
    if(!Number.isFinite(w.scan)||w.scan<0||w.scan>1) throw Error('扫描位置必须在 0 与 1 之间。');
    return {title:w.title.trim(),lines:validateLines(w.lines),inks:w.inks.map(c=>c.toLowerCase()),scan:w.scan};
  }
  function validateFile(obj) {
    if(obj?.format!=='crossing-impressions/1'||!Array.isArray(obj.proofs)||obj.proofs.length>24) throw Error('请选择有效的交错印痕 JSON（最多 24 张印样）。');
    return {format:obj.format,work:validateWork(obj.work),proofs:obj.proofs.map(validateWork)};
  }
  function family(seed,count=10) {
    let s=seed>>>0;
    const random=()=>{s=(Math.imul(1664525,s)+1013904223)>>>0;return s/4294967296};
    const ladder=()=>Array.from({length:count},(_,i)=>Math.round((i+.15+.7*random())*100/count));
    const left=ladder(),right=ladder();
    for(let i=count-1;i>0;i--){const j=Math.floor(random()*(i+1));[right[i],right[j]]=[right[j],right[i]];}
    return left.map((a,i)=>[a,right[i]]);
  }
  const api={motifs,palettes,y,analyze,crossingSites,lineLabel,validateWork,validateFile,family};
  root.PressCore=api;
  if(typeof module!=='undefined')module.exports=api;
})(globalThis);
