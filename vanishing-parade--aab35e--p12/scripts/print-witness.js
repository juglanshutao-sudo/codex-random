/* Uses the exported SVG paint order. No dependency on the geometry model or its answer. */
"use strict";
function readMarks(svg) {
  const shapes = [];
  for (const match of svg.matchAll(/<(polygon|polyline)\s+([^>]+)>/g)) {
    const a = Object.fromEntries([...match[2].matchAll(/([\w-]+)="([^"]*)"/g)].map(m=>[m[1],m[2]]));
    if (!a["data-mark"]) continue;
    shapes.push({id:a["data-mark"],tag:match[1],color:match[1]==="polygon"?a.fill:a.stroke,
      width:Number(a["stroke-width"]||0),pts:a.points.split(" ").map(s=>s.split(",").map(Number))});
  }
  return shapes;
}
function inside(s,x,y) {
  let hit=false;
  for (let i=0,j=s.pts.length-1;i<s.pts.length;j=i++) {
    const [a,b]=s.pts[j],[c,d]=s.pts[i];
    if (s.tag==="polygon") {
      if ((b>y)!==(d>y) && x<(c-a)*(y-b)/(d-b)+a) hit=!hit;
    } else if (i>0) {
      const dx=c-a,dy=d-b,t=Math.min(1,Math.max(0,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy)));
      if (Math.hypot(x-a-t*dx,y-b-t*dy)<=s.width/2) return true;
    }
  }
  return hit;
}
function lum(hex) {
  const vals=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255)
    .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
  return vals[0]*.2126+vals[1]*.7152+vals[2]*.0722;
}
function sample(upper,id) {
  const line=upper.find(s=>s.id===id), [a,b]=line.pts.slice(-2);
  const contrasts=[];
  for(let i=0;i<25;i++) {
    const t=.75+.25*(i+.5)/25,x=a[0]+(b[0]-a[0])*t,y=a[1]+(b[1]-a[1])*t;
    const stack=upper.filter(s=>inside(s,x,y));
    if(stack.at(-1)?.id!==id) throw Error("occluded endpoint");
    const fg=lum(line.color),bg=lum(stack.at(-2)?.color||"#fff9eb");
    contrasts.push((Math.max(fg,bg)+.05)/(Math.min(fg,bg)+.05));
  }
  return {id,legible:contrasts.filter(c=>c>=3).length,samples:25,min_contrast:+Math.min(...contrasts).toFixed(3)};
}
function inspectPaper(blank,proof,complete){
  const B=readMarks(blank),F=readMarks(complete),upper=B.filter(s=>s.id[0]==="U");
  const tips=upper.filter(s=>s.tag==="polyline" && s.color==="#edb561" && s.pts.at(-1)[1]===0
    && [1,2].includes(Math.floor(s.pts.at(-1)[0]/64)));
  if(tips.length!==2)throw Error("expected exactly two witnesses");
  const missing=F.filter(s=>!B.some(other=>other.id===s.id));
  if(missing.length!==1||missing[0].id.slice(0,2)!=="LB")throw Error("blank must omit the inverse stroke");
  if(!blank.includes('data-guide="eye"')||!blank.includes("on the BLANK strips"))throw Error("blank guide missing");
  const guide=blank.match(/<g data-guide="blank-B">([\s\S]*?)<\/g>/)[1];
  const xs=[...guide.matchAll(/<line x1="([^"]+)"/g)].map(m=>Number(m[1]));
  if(new Set(xs).size!==4||xs.length!==8||guide.includes("data-mark"))throw Error("expected four neutral ticks");
  const transparent=readMarks(proof).filter(s=>s.id[0]==="U");
  const blankSamples=tips.map(s=>sample(upper,s.id)),proofSamples=tips.map(s=>sample(transparent,s.id));
  if(blankSamples.some(v=>v.legible!==25)||proofSamples.some(v=>v.legible!==0))throw Error("witness contrast");
  return {blank:blankSamples,transparent:proofSamples,blank_omissions:missing.length,neutral_ticks:4};
}
if(typeof module==="object"){
  module.exports={inspectPaper};
  if(require.main===module){
    const fs=require("node:fs"),path=require("node:path"),root=path.resolve(__dirname,"..");
    const result={};
    for(const name of ["quay","lantern"]){
      const read=mode=>fs.readFileSync(path.join(root,"print",name+"-"+mode+".svg"),"utf8");
      result[name]=inspectPaper(read("blank"),read("proof"),read("complete"));
    }
    require("node:assert/strict").deepEqual(result,require("../evidence/print-witness.json"));
    console.log(JSON.stringify(result,null,2));
  }
}
