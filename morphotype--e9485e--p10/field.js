/* Two Float32 concentration fields on a fixed four-neighbour lattice. */
(function (scope) {
  "use strict";
  const W=224, H=144, N=W*H;
  const plates=[
    {name:"Ember reef", ink:"Vermilion / ochre", seed:1743, feed:.036, kill:.060, age:680,
      colors:[[30,27,28],[54,35,39],[126,47,49],[223,77,44],[251,151,74],[255,221,149]]},
    {name:"Glacial drift", ink:"Indigo / celadon", seed:2381, feed:.032, kill:.061, age:820,
      colors:[[20,31,48],[27,53,73],[45,83,116],[92,154,164],[165,205,184],[235,231,177]]},
    {name:"Pollen chain", ink:"Aubergine / saffron", seed:6907, feed:.035, kill:.0645, age:950,
      colors:[[41,29,46],[69,40,64],[124,62,80],[216,113,65],[245,184,69],[252,238,160]]}
  ];
  function random(seed) {
    let s=seed>>>0;
    return () => { s=(Math.imul(1664525,s)+1013904223)>>>0; return s/4294967296; };
  }
  class Field {
    constructor(plate=0,seed=plates[plate].seed) {
      this.plate=plate; this.seed=seed; this.age=0;
      this.feed=plates[plate].feed; this.kill=plates[plate].kill;
      this.u=new Float32Array(N).fill(1); this.v=new Float32Array(N);
      this.a=new Float32Array(N); this.b=new Float32Array(N); this.wall=new Uint8Array(N);
      this.left=new Int32Array(N);this.right=new Int32Array(N);
      this.up=new Int32Array(N);this.down=new Int32Array(N);
      this.neighbours();
    }
    neighbours() {
      const wall=this.wall;
      for(let i=0;i<N;i++){
        this.left[i]=i%W && !wall[i-1] ? i-1:i;
        this.right[i]=i%W<W-1 && !wall[i+1]? i+1:i;
        this.up[i]=i>=W && !wall[i-W]? i-W:i;
        this.down[i]=i<N-W && !wall[i+W]? i+W:i;
      }
    }
    brush(cx,cy,r,tool) {
      for(let y=Math.max(0,Math.ceil(cy-r));y<=Math.min(H-1,cy+r);y++){
        for(let x=Math.max(0,Math.ceil(cx-r));x<=Math.min(W-1,cx+r);x++){
          if((x-cx)**2+(y-cy)**2>r*r) continue;
          const i=y*W+x;
          if(tool==="reagent"){
            if(!this.wall[i]) {this.u[i]=.36; this.v[i]=.64;}
          } else {
            this.wall[i]=tool==="barrier" ? 1:0;
            this.u[i]=1;this.v[i]=0;
          }
        }
      }
      if(tool!=="reagent") this.neighbours();
    }
    grow(count=1) {
      const {left,right,up,down,wall,feed,kill}=this;
      for(let s=0;s<count;s++){
        const {u,v,a,b}=this;
        for(let i=0;i<N;i++){
          if(wall[i]) {a[i]=1;b[i]=0;continue;}
          const ui=u[i], vi=v[i],l=left[i],r=right[i],t=up[i],d=down[i];
          const reaction=ui*vi*vi;
          a[i]=Math.max(0,Math.min(1,ui+.16*(u[l]+u[r]+u[t]+u[d]-4*ui)-reaction+feed*(1-ui)));
          b[i]=Math.max(0,Math.min(1,vi+.08*(v[l]+v[r]+v[t]+v[d]-4*vi)+reaction-(feed+kill)*vi));
        }
        this.u=a;this.a=u;this.v=b;this.b=v;this.age++;
      }
    }
    start() {
      const rng=random(this.seed);
      // Each plate has its own gesture: a diagonal plume, two eddies, or a garland.
      const dots=[74,76,95][this.plate];
      for(let j=0;j<dots;j++){
        const t=rng(),jitter=(rng()-.5),n=(rng()-.5);
        let x,y;
        if(this.plate===0) {
          x=18+191*t+14*jitter;
          y=108-69*t+13*Math.sin(t*10)+n*(23+28*Math.sin(t*Math.PI)**2);
          if(j%7===0){ x+=6; y-=32; }
        }else if(this.plate===1){
          const theta=t*Math.PI*2; const offset=j%2===0?0:1;
          x=64+offset*101+(28+19*jitter)*Math.cos(theta);
          y=65+offset*12+(33+24*n)*Math.sin(theta);
        }else{
          x=16+190*t+18*jitter;
          y=73+Math.sin(t*12)*29+n*48;
        }
        this.brush(x,y,1.9+rng()*2.4,"reagent");
      }
      this.grow(plates[this.plate].age);
      return this;
    }
    save() {
      return {format:"morphotype/1",width:W,height:H,plate:this.plate,seed:this.seed,
        age:this.age,feed:this.feed,kill:this.kill,u:Array.from(this.u),v:Array.from(this.v),wall:Array.from(this.wall)};
    }
    static open(p) {
      const inRange=(n,lo,hi)=>Number.isFinite(n)&&n>=lo&&n<=hi;
      const integer=(n,lo,hi)=>Number.isSafeInteger(n)&&inRange(n,lo,hi);
      if(!p||p.format!=="morphotype/1"||p.width!==W||p.height!==H||
        !integer(p.plate,0,2)||!integer(p.seed,0,4294967295)||!integer(p.age,0,Number.MAX_SAFE_INTEGER-1)||
        !inRange(p.feed,.020,.060)||!inRange(p.kill,.050,.070)||
        ![p.u,p.v].every(a=>Array.isArray(a)&&a.length===N&&a.every(n=>inRange(n,0,1)))||
        !Array.isArray(p.wall)||p.wall.length!==N||!p.wall.every(n=>n===0||n===1))
        throw Error("Invalid field data or unsupported format.");
      if(p.wall.some((v,i)=>v&&(p.u[i]!==1||p.v[i]!==0)))
        throw Error("Barrier cells contain reagent.");
      const f=new Field(p.plate,p.seed);
      Object.assign(f,{age:p.age,feed:p.feed,kill:p.kill});
      f.u.set(p.u);f.v.set(p.v);f.wall.set(p.wall);f.neighbours();return f;
    }
  }
  // Continuous ink ramp plus directional relief from the local V slope.
  function pixels(f, scale=3) {
    const width=W*scale,height=H*scale,out=new Uint8ClampedArray(width*height*4);
    const colors=plates[f.plate].colors, thresholds=[0,.025,.075,.15,.26,.42];
    for(let y=0;y<height;y++){
      const cy=y/scale,iy=Math.floor(cy),fy=cy-iy;
      for(let x=0;x<width;x++){
        const cx=x/scale,ix=Math.floor(cx),fx=cx-ix,i=iy*W+ix;
        const ix1=ix<W-1?i+1:i,iy1=iy<H-1?i+W:i,ixy=iy1+Number(ix<W-1);
        const upper=f.v[i]*(1-fx)+f.v[ix1]*fx, lower=f.v[iy1]*(1-fx)+f.v[ixy]*fx;
        const t=(1-fy)*upper+fy*lower;
        let c=0;while(c<4&&t>thresholds[c+1]) c++;
        const q=Math.min(1,(t-thresholds[c])/(thresholds[c+1]-thresholds[c]));
        const light=Math.max(-.22,Math.min(.22,(upper-lower+f.v[i]-f.v[ix1])*1.55));
        // Fixed cell/paper grain, independent of frame number.
        const grain=((Math.imul(x+19,7349)^Math.imul(y+3,1931))%13-6)*.37;
        const contour=Math.min(Math.abs(t-.052),Math.abs(t-.117),Math.abs(t-.201),Math.abs(t-.31));
        const etched=1-.43*Math.max(0,1-contour/.009);
        const pos=(y*width+x)*4;
        const barrier=f.wall[Math.min(H-1,Math.round(cy))*W+Math.min(W-1,Math.round(cx))];
        for(let k=0;k<3;k++)
          out[pos+k]=barrier ? [141,146,140][k]+grain:((1-q)*colors[c][k]+q*colors[c+1][k])*(1+light)*etched+grain;
        out[pos+3]=255;
      }
    }
    return out;
  }
  const api={Field,plates,pixels,W,H};
  if(typeof module!=="undefined" && module.exports)module.exports=api;
  else scope.Morphotype=api;
})(globalThis);
