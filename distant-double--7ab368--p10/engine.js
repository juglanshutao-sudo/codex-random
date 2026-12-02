'use strict';
const PrintEngine = (() => {
  const width=640, height=480;
  // Separable, normalized Gaussian. Replicate image boundaries to preserve DC.
  function blur(a,w,h,sigma){
    if (!(Number.isFinite(sigma)&&sigma>0&&sigma<=30&&a.length===w*h)) throw new RangeError('滤波参数无效');
    const r=Math.ceil(sigma*3), kernel=[];
    for(let k=-r;k<=r;k++) kernel.push(Math.exp(-k*k/(2*sigma*sigma)));
    const sum=kernel.reduce((x,y)=>x+y);
    for(let k=0;k<kernel.length;k++) kernel[k]/=sum;
    const tmp=new Float32Array(a.length),out=new Float32Array(a.length);
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      let v=0;for(let k=-r;k<=r;k++)v+=kernel[k+r]*a[y*w+Math.max(0,Math.min(w-1,x+k))];tmp[y*w+x]=v;
    }
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      let v=0;for(let k=-r;k<=r;k++)v+=kernel[k+r]*tmp[Math.max(0,Math.min(h-1,y+k))*w+x];out[y*w+x]=v;
    }
    return out;
  }
  function combine(far,near,w,h,sL,sH,palette){
    const low=blur(far,w,h,sL), smooth=blur(near,w,h,sH), buffers=[0,1,2].map(()=>new Uint8ClampedArray(w*h*4));
    let clipped=0;
    for(let i=0;i<w*h;i++){
      const detail=near[i]-smooth[i],tone=.57+.25*(low[i]-1)+.62*detail;
      if(tone<0||tone>1)clipped++;
      const tones=[tone,low[i],.5+.65*detail];
      for(let k=0;k<3;k++){
        const value=Math.min(1,Math.max(0,tones[k])),half=value<.5?0:1,frac=value*2-half;
        for(let c=0;c<3;c++)buffers[k][i*4+c]=palette[half][c]*(1-frac)+palette[half+1][c]*frac;
        buffers[k][i*4+3]=255;
      }
    }
    return {buffers,clipped};
  }
  // Integral of a piecewise-constant pixel field at arbitrary subpixel coordinates.
  // Bilinear interpolation of the four adjacent integral-grid samples is exact.
  function areaSampler(rgba,w,h){
    const stride=w+1, sum=new Uint32Array(stride*(h+1)*3);
    for(let y=0;y<h;y++){
      const running=[0,0,0];
      for(let x=0;x<w;x++)for(let c=0;c<3;c++){
        running[c]+=rgba[(y*w+x)*4+c];
        sum[((y+1)*stride+x+1)*3+c]=sum[(y*stride+x+1)*3+c]+running[c];
      }
    }
    function integrate(x,y,c){
      const x0=Math.min(w-1,Math.floor(x)),y0=Math.min(h-1,Math.floor(y));
      const dx=x-x0,dy=y-y0,i=(y0*stride+x0)*3+c;
      return (1-dy)*((1-dx)*sum[i]+dx*sum[i+3])+dy*((1-dx)*sum[i+stride*3]+dx*sum[i+stride*3+3]);
    }
    return (tw,th)=>{
      if(tw===w&&th===h)return rgba;
      const out=new Uint8ClampedArray(tw*th*4),sx=w/tw,sy=h/th;
      for(let y=0;y<th;y++)for(let x=0;x<tw;x++){
        const x0=x*sx,y0=y*sy,x1=(x+1)*sx,y1=(y+1)*sy,i=(y*tw+x)*4;
        for(let c=0;c<3;c++)out[i+c]=(integrate(x1,y1,c)-integrate(x0,y1,c)-integrate(x1,y0,c)+integrate(x0,y0,c))/(sx*sy);
        out[i+3]=255;
      }
      return out;
    };
  }
  return {width,height,blur,combine,areaSampler};
})();
if(typeof module!=='undefined')module.exports=PrintEngine;
