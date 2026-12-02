// The document grid and export size stay fixed. Only the visible sheet window moves.
const SheetWindow=(()=>{
  const {W,H,SCALE}=BridgeGeometry;
  let scale=1,x=0,y=0;
  const clamp=(n,low,high)=>Math.min(high,Math.max(low,n));
  function focus(p,nextScale=scale){
    scale=nextScale;
    x=clamp(Math.round(p.x-W/(2*scale)),0,W-W/scale);
    y=clamp(Math.round(p.y-H/(2*scale)),0,H-H/scale);
  }
  function reset(){focus({x:W/2,y:H/2},1);}
  function centre(){return {x:x+W/(2*scale),y:y+H/(2*scale)};}
  function pan(dx,dy){
    const p=centre();
    focus({x:p.x+dx*W/(4*scale),y:p.y+dy*H/(4*scale)});
  }
  function reveal(p){
    if(p.x<x||p.y<y||p.x>=x+W/scale||p.y>=y+H/scale)focus(p);
  }
  function screen(p){return {x:(p.x-x)*scale/W,y:(p.y-y)*scale/H};}
  function render(){
    const $=id=>document.getElementById(id);
    const transform='scale('+scale+') translate('+(-x/W*100)+'%, '+(-y/H*100)+'%)';
    $('art').style.transform=transform;$('overlay').style.transform=transform;
    $('zoom').textContent=scale===1?'局部放大 3×':'返回全幅';
    $('zoom').setAttribute('aria-pressed',scale!==1);
    $('panbar').hidden=scale===1;
    $('panLeft').disabled=x===0;$('panUp').disabled=y===0;
    $('panRight').disabled=x>=W-W/scale;$('panDown').disabled=y>=H-H/scale;
    $('rangeReadout').textContent='36 × 24 mm';
    document.querySelectorAll('.measure span').forEach((mark,i)=>{
      mark.textContent=Number(((x+i*W/(4*scale))*SCALE).toFixed(2))+(i===4?' mm':'');
    });
  }
  return {focus,reset,centre,pan,reveal,render,screen,get scale(){return scale;}};
})();
