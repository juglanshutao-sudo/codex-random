"use strict";
const Screen = (() => {
  const {width, height, offset, palette, color} = Optics;
  function make(canvas) {
    const ctx = canvas.getContext("2d", {willReadFrequently:true});
    const layer = document.createElement("canvas");
    layer.width = canvas.width = width; layer.height = canvas.height = height;
    const mask = layer.getContext("2d", {willReadFrequently:true});
    const frame = ctx.createImageData(width, height);
    let masks = [];
    function paint(layers, lamps, shifts) {
      masks = lamps.map((x, i) => {
        mask.setTransform(1,0,0,1,0,0);
        mask.clearRect(0,0,width,height);
        mask.fillStyle = mask.strokeStyle = "#fff"; mask.lineJoin = mask.lineCap = "round";
        for(const [j, item] of layers.entries()){
          const [sx, sy] = shifts[j] || [0,0];
          const dx = offset(x, sx, item.z);
          const dy = offset([12,-10,3][i], sy, item.z);
          mask.setTransform(1,0,0,1,dx,dy);
          for(const piece of item.pieces){
            if(piece.weight){mask.lineWidth=piece.weight; mask.stroke(piece.path);}
            else mask.fill(piece.path, "evenodd");
          }
        }
        return mask.getImageData(0,0,width,height).data;
      });
      const dest = frame.data;
      const [r,g,b] = masks;
      for(let n=0;n<dest.length;n+=4) {
        const a=r[n+3], c=g[n+3], d=b[n+3];
        const flat=(a===0||a===255)&&(c===0||c===255)&&(d===0||d===255);
        const rgb=flat?palette[(a?1:0)|(c?2:0)|(d?4:0)]:color([1-a/255,1-c/255,1-d/255]);
        dest[n]=rgb[0]; dest[n+1]=rgb[1]; dest[n+2]=rgb[2]; dest[n+3]=255;
      }
      ctx.putImageData(frame,0,0);
    }
    function sample(x,y){
      const p=(Math.round(y)*width+Math.round(x))*4;
      return {blocked:masks.map(m=>m[p+3]/255), rgb:Array.from(frame.data.slice(p,p+3))};
    }
    return {paint,sample};
  }
  return {make};
})();
