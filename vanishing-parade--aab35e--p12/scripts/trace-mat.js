/* Verify both queries and windows against released ink, CSV and physical cut sheets. */
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const root=path.resolve(__dirname,".."),read=name=>fs.readFileSync(path.join(root,name),"utf8");
const ctx=vm.createContext({});
for(const n of ["geometry.js","tracing.js"])vm.runInContext(read(n),ctx);
const {Parade:P,Tracing:T}=ctx;
const attr=(s,k)=>s.match(new RegExp("(?:^|\\s)"+k+'="([^"]*)"'))?.[1];
function ink(svg){
  return new Map([...svg.matchAll(/<(?:polygon|polyline)\b[^>]+>/g)]
    .map(m=>[attr(m[0],"data-mark"),attr(m[0],"points")]).filter(([id])=>id && /^[UL][A-G]\./.test(id)));
}
function inspect(key){
  const views=[0,1].map(p=>ink(read("evidence/"+key+"-"+p+".svg")));
  const ledger=new Map(read("evidence/"+key+"-ledger.csv").trim().split("\n").slice(1).map(l=>l.split(",")).map(row=>[row[0],row]));
  const n=P.editions[key].modules.length+1,book=T.routes(key);
  assert.ok(views.every(v=>v.size===book.length) && ledger.size===book.length);
  let projections=0,memberships=0;
  for(const r of book){
    const row=ledger.get(r.id);
    assert.ok(row && row[1]===r.side && row[3]===r.name);
    for(const phase of [0,1]){
      const s=r.stops[phase],pts=s.coords.map(pt=>pt.join(",")).join(" "),actual=views[phase].get(r.id);
      assert.equal(pts,actual,r.id);
      const dest=Math.floor(parseFloat(actual)/64);
      assert.equal(s.dest,dest);assert.equal(row[4+phase],P.labels[dest]);
      const svg=T.windowSVG(book,r,phase),pin=svg.match(/<g data-pin="([^"]+)"[^>]*>([\s\S]*?)<\/g>/);
      assert.equal(pin[1],r.id);assert.equal(attr(pin[2],"points"),actual);projections++;
    }
    assert.ok(r.stops[0].coords.every(([x,y],i)=>Math.abs(r.stops[1].coords[i][0]-x-(r.side==="U"?-64:0))<1e-9 && r.stops[1].coords[i][1]===y));
  }
  for(const mode of ["slot","source"])for(const phase of [0,1]){
    const seen=new Set();
    for(let i=0;i<n;i++)for(const r of T.subset(book,mode,i,phase)){
      const expected=mode==="slot"?Math.floor(parseFloat(views[phase].get(r.id))/64):P.labels.indexOf(ledger.get(r.id)[4]);
      assert.equal(i,expected);assert.ok(!seen.has(r.id));seen.add(r.id);memberships++;
    }
    assert.equal(seen.size,book.length);
  }
  assert.equal(T.subset(book,"slot",n-1,1).length,0);
  const mat=read("print/"+key+"-mat.svg"),cut=read("print/"+key+"-complete.svg").match(/<rect [^>]*fill="#fff9eb"[^>]*>/)[0];
  const elem=id=>mat.match(new RegExp('<[^>]*\\sid="'+id+'"[^>]*>'))[0];
  const point=id=>elem(id).match(/d="M([\d.]+) ([\d.]+)l/).slice(1).map(Number);
  const [a,b]=[point("stop-1"),point("stop-2")],w=Number(attr(cut,"width")),h=Number(attr(cut,"height"));
  const number=(id,k)=>Number(attr(elem(id),k));
  assert.equal(a[0]-b[0],32);assert.equal(a[1],b[1]);
  assert.equal(number("lower-bed","x"),a[0]);assert.equal(number("runway","x"),b[0]);
  assert.equal(number("lower-bed","width"),w);assert.equal(number("runway","width"),w+32);
  assert.equal(number("lower-bed","height"),h);assert.equal(number("runway","height"),h);
  assert.equal(number("runway","y")+h,number("lower-bed","y"));
  assert.equal(number("gauge-50","x2")-number("gauge-50","x1"),50);
  return {physical_marks:book.length,projection_checks:projections,index_memberships:memberships,
    empty_last_slot:true,bed_mm:[w,h],mat_stops_mm:[a,b],travel_mm:32,scale_bar_mm:50};
}
const result=Object.fromEntries(Object.keys(P.editions).map(k=>[k,inspect(k)]));
console.log(JSON.stringify(result,null,2));
