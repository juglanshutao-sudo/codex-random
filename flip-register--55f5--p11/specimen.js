"use strict";
// Left wing authored in 40 × 32 cell coordinates, reflected across the thorax.
function emberMoth() {
  const {W,H,blank,line,make}=Flip;
  const wing=blank().pixels;
  function polygon(points, ink) {
    function inside(x,y) {
      let cross=false;
      for(let i=0,j=points.length-1;i<points.length;j=i++) {
        const [a,b]=points[i], [c,d]=points[j];
        if((b>y)!==(d>y) && x<(c-a)*(y-b)/(d-b)+a) cross=!cross;
      }
      return cross;
    }
    for(let y=0;y<H;y++) for(let x=0;x<20;x++) if(inside(x+.5,y+.5)) wing[y*W+x]=ink;
  }
  // Hindwing: scalloped hem, a cool eyespot and a small tail.
  polygon([[18,14],[20,19],[17,26],[13,29],[12,26],[9,27],[8,25],[6,25],[4,22],[5,17],[11,15]],1);
  polygon([[18,16],[19,19],[16,25],[13,27],[13,24],[10,25],[9,23],[7,23],[6,21],[8,18]],3);
  polygon([[18,17],[18,20],[15,24],[12,24],[9,22],[8,20],[12,19]],4);
  polygon([[10,19],[14,18],[16,19],[16,22],[14,24],[11,23],[10,22]],1);
  polygon([[11,20],[14,19],[15,20],[14,22],[12,22]],7);
  wing[20*W+13]=8;
  // Forewing: dark costal edge, amber bands, pale windows, blue tip scales.
  polygon([[1,3],[6,4],[11,6],[15,9],[19,12],[20,16],[17,18],[14,18],[11,20],[8,20],[6,19],[5,20],[3,18],[3,16],[2,15],[2,12],[1,11]],1);
  polygon([[3,5],[7,6],[12,8],[17,12],[19,14],[17,16],[14,16],[11,18],[8,18],[6,17],[5,17],[4,15],[4,12]],3);
  polygon([[5,6],[10,8],[15,11],[18,14],[16,15],[14,15],[10,17],[7,17],[6,15],[5,13]],4);
  polygon([[6,6],[10,8],[14,10],[17,13],[14,12],[10,10],[6,9]],5);
  polygon([[3,5],[5,6],[8,9],[11,11],[15,12],[16,14],[12,13],[9,12],[5,9]],1);
  polygon([[3,7],[5,9],[6,11],[5,12],[4,11]],7);
  polygon([[6,11],[8,12],[9,14],[7,14]],6);
  polygon([[9,12],[12,13],[13,14],[11,15]],5);
  polygon([[4,13],[5,13],[6,15],[5,15]],8);
  wing[16*W+6]=5; wing[17*W+9]=6; wing[15*W+12]=6;
  const poses=[[1,0,180],[.86,-1,90],[.61,-2,80],[.38,-3,145],[.61,-2,95],[.86,-1,110]];
  return make("Ember moth",poses.map(([scale,rise,ms])=>{
    const f=blank(ms);
    function set(x,y,ink) {if(x>=0&&x<W&&y>=0&&y<H) f.pixels[y*W+x]=ink}
    function pair(x,y,ink) {set(x,y,ink); set(W-1-x,y,ink)}
    // Inverse nearest-cell sampling preserves continuous silhouettes during folding.
    for(let y=0;y<H;y++) for(let x=0;x<20;x++){
      const sx=Math.round(19-(19-x)/scale);
      const sy=y-Math.round(rise*(19-sx)/18);
      if(sx>=0&&sy>=0&&sy<H && wing[sy*W+sx]) pair(x,y,wing[sy*W+sx]);
    }
    line([18,10],[15,6],(x,y)=>pair(x,y,1));
    pair(15,5,2);pair(14,5,2);pair(16,6,1);
    for(let y=9;y<25;y++) pair(19,y,1);
    for(let y=11;y<18;y++) pair(18,y,1);
    pair(19,10,6);pair(18,11,5);pair(19,12,3);pair(19,13,5);
    pair(19,15,2);pair(18,15,3);pair(19,17,5);pair(19,19,2);pair(19,21,3);
    return f;
  }));
}
