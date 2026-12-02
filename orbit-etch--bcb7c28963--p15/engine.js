// A single deterministic orbit. Row i lists the possible successors of map i.
export function trace(p, width, height, layer=-1) {
  const hits = new Uint32Array(width * height);
  const visits = [0,0,0,0], edges = Array.from({length:4}, () => [0,0,0,0]);
  const cdf = p.weights.map(row => {
    const total = row.reduce((a,b) => a+b);
    let sum = 0;
    return row.map(n => (sum += n) / total);
  });
  const [left,bottom,right,top] = p.bounds;
  const sx = width/(right-left), sy = height/(top-bottom);
  const samples = Math.round(width * height * p.density);
  let state = p.seed, x = 0, y = 0, last = 0, inside = 0, layerInside = 0;
  for (let i = -40; i < samples; i++) {
    state = (Math.imul(1664525,state) + 1013904223) >>> 0;
    const u = state / 4294967296, row = cdf[last];
    const next = u < row[0] ? 0 : u < row[1] ? 1 : u < row[2] ? 2 : 3;
    const [a,b,c,d,e,f] = p.maps[next];
    const nx = a*x + b*y + e;
    y = c*x + d*y + f;
    x = nx;
    if (i >= 0) {
      edges[last][next]++;
      visits[next]++;
      const col = Math.floor((x-left)*sx), r = Math.floor((top-y)*sy);
      if (col>=0 && col<width && r>=0 && r<height) {
        if(layer===-1 || next===layer){hits[r*width+col]++;layerInside++;}
        inside++;
      }
    }
    last = next;
  }
  return {hits,visits,edges,samples,inside,layerInside};
}
function rgb(hex) {
  return [1,3,5].map(offset => parseInt(hex.slice(offset,offset+2),16));
}
export function expose(p, hits) {
  const palette = [p.paper,...p.inks].map(rgb);
  const histogram = new Uint32Array(4096);
  let filled = 0;
  for (const n of hits) if(n) {histogram[Math.min(4095,n)]++; filled++;}
  let percentile = 1, sum = 0;
  for (;percentile<4095;percentile++) {
    sum += histogram[percentile];
    if(sum >= filled*.97) break;
  }
  const pixels = new Uint8ClampedArray(hits.length*4);
  const lut = new Uint8ClampedArray(4096*4);
  for(let n=0;n<4096;n++){
    const t = n ? Math.min(1,(.18+.82*Math.log1p(n)/Math.log1p(percentile))*p.exposure) : 0;
    const start = t < .29 ? 0 : t < .66 ? 1 : 2;
    const stops = [0,.29,.66,1];
    const f = (t-stops[start])/(stops[start+1]-stops[start]);
    for(let j=0;j<3;j++) lut[4*n+j] = palette[start][j]*(1-f)+palette[start+1][j]*f;
    lut[4*n+3] = 255;
  }
  const packed = new Uint32Array(pixels.buffer), packedLut = new Uint32Array(lut.buffer);
  for(let i=0;i<hits.length;i++) packed[i] = packedLut[Math.min(hits[i],4095)];
  return {pixels,filled};
}

// Analyze structural reachability separately from the finite sampled counts.
// A forced cycle is reported only if every step from the initial state has one exit.
export function topology(weights){
  const exits=weights.map(row=>row.map((w,i)=>w>0?i:-1).filter(i=>i>=0));
  const reachable=[true,false,false,false], queue=[0];
  for(const state of queue){
    for(const next of exits[state])if(!reachable[next]){reachable[next]=true;queue.push(next);}
  }
  const path=[];
  let state=0;
  while(!path.includes(state) && exits[state].length===1){
    path.push(state);state=exits[state][0];
  }
  const repeated=path.indexOf(state);
  return {reachable,forcedCycle:repeated<0?[]:path.slice(repeated)};
}
