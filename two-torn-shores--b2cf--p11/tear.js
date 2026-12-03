// The integer after seam[y] is the first pixel belonging to the east shore.
const PaperTear = (() => {
  const width = 1000, height = 600, radius = 15;
  const scenes = ['departure','missed','home'];
  const samples = {
    line: [[.54,0],[.52,.27],[.49,.57],[.48,1]],
    bend: [[.43,0],[.40,.28],[.58,.54],[.61,.68],[.46,1]]
  };
  const bounded = (x,lo,hi) => Math.max(lo,Math.min(hi,x));
  function noise(x,y,seed) {
    let n = Math.imul(x ^ seed,374761393) + Math.imul(y,668265263);
    n = Math.imul(n ^ (n >>> 13),1274126177);
    return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
  }
  function validate(v) {
    const bad = () => { throw new Error('版谱格式有误。请选取从此工作台导出的 JSON。'); };
    if (!v || v.format !== 'two-shores/1' || !scenes.includes(v.scene) ||
        !Number.isInteger(v.seed) || v.seed < 0 || v.seed>999999 ||
        !Number.isInteger(v.gap) || v.gap<0 || v.gap>120 ||
        !Array.isArray(v.anchors) || v.anchors.length===1 || v.anchors.length>80) bad();
    const finish=v.finish===undefined?'pulp/1':v.finish;
    if(!['pulp/1','fiber/3'].includes(finish)) bad();
    let previous = -1;
    for (const a of v.anchors) {
      if (!Array.isArray(a) || a.length!==2 || !a.every(Number.isFinite) || a[0]<.025 || a[0]>.975 ||
          a[1]<0 || a[1]>1 || Math.round(a[1]*(height-1))<=previous) bad();
      previous = Math.round(a[1]*(height-1));
    }
    if (v.anchors.length && (v.anchors[0][1]!==0 || v.anchors.at(-1)[1]!==1)) bad();
    if (!v.anchors.length && v.gap!==0) bad();
    return {format:'two-shores/1',scene:v.scene,seed:v.seed,gap:v.gap,finish,anchors:v.anchors.map(a=>a.slice())};
  }
  function guided(anchors) {
    const rows=new Int16Array(height), fixed=new Set();
    const pins=anchors.map(([x,y])=>[Math.round(x*width),Math.round(y*(height-1))]);
    for (let i=1;i<pins.length;i++) {
      const [x1,y1]=pins[i-1],[x2,y2]=pins[i];
      fixed.add(y1); fixed.add(y2);
      for (let y=y1;y<=y2;y++) rows[y]=Math.round(x1+(x2-x1)*(y-y1)/(y2-y1));
    }
    return {rows,fixed};
  }
  function grainSlope(x,y,seed) {
    return .57*Math.sin(y/93+seed%21) + .45*Math.cos(x/105+seed%13);
  }
  function threadRows(cut,anchors,seed) {
    const guide=guided(anchors).rows;
    const fibers=[];
    for(let y=1;y<height;y++) {
      const lo=Math.max(0,y-6),hi=Math.min(height-1,y+6);
      const hand=(guide[hi]-guide[lo])/(hi-lo);
      const grain=grainSlope(cut[y],y,seed);
      // The mismatch of the paper and gesture tangents controls delamination.
      const shear=Math.sin(Math.atan(hand)-Math.atan(grain));
      const bundle=.5+.5*Math.sin(y*.085+cut[y]*.031+seed%73);
      const fleck=noise(cut[y],y,seed);
      const depth=1.15+1.7*bundle+1.65*Math.abs(shear);
      const length=depth+(.8+3*bundle+3.4*Math.abs(shear))*(.5+fleck);
      const angle=.95*Math.tanh(2.7*grain+.42*shear)-.33*shear;
      fibers.push({y,depth,dx:length*Math.cos(angle),dy:length*Math.sin(angle),
                   curl:shear*(2.5+fleck),wisp:fleck,bundle});
    }
    return fibers;
  }
  function seam(anchors,seed) {
    if (!anchors.length) return null;
    const {rows,fixed}=guided(anchors), n=2*radius+1;
    const back=new Int8Array(n*height);
    let prev=new Float64Array(n).fill(Infinity), next=new Float64Array(n);
    prev[radius]=0;
    for (let y=1;y<height;y++) {
      next.fill(Infinity);
      for (let j=0;j<n;j++) {
        if (fixed.has(y) && j!==radius) continue;
        const x=rows[y]+j-radius;
        const angle=grainSlope(x,y,seed);
        const tooth=Math.abs(Math.sin(x/4.6 - y*.22*angle + seed%47));
        const resist=.96*tooth + .48*noise(x,y,seed) + .018*Math.abs(j-radius);
        for (let k=Math.max(0,j-2);k<=Math.min(n-1,j+2);k++) {
          const cost=prev[k]+resist+.17*Math.abs(j-k-angle);
          if (cost<next[j]) {next[j]=cost;back[y*n+j]=k;}
        }
      }
      [prev,next]=[next,prev];
    }
    let j=radius;
    const result=new Int16Array(height);
    for (let y=height-1;y>=0;y--) {result[y]=rows[y]+j-radius;j=back[y*n+j];}
    return result;
  }
  function split(source,cut) {
    const left=new Uint8ClampedArray(source.length),right=new Uint8ClampedArray(source.length);
    for (let y=0;y<height;y++) {
      const begin=y*width*4,mid=begin+cut[y]*4,end=begin+width*4;
      left.set(source.subarray(begin,mid),begin);right.set(source.subarray(mid,end),mid);
    }
    return [left,right];
  }
  return {width,height,scenes,samples,bounded,noise,validate,guided,grainSlope,threadRows,seam,split};
})();
if (typeof module!=='undefined') module.exports=PaperTear;
