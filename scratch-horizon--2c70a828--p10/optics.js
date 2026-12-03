(function(root) {
  "use strict";
  const WIDTH = 1000, HEIGHT = 590, LIMIT = 38;
  const DEPTHS = [[24,56],[62,102],[110,158]];
  const radians = degrees => degrees * Math.PI / 180;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  function glint(point, r, degrees) {
    const a = radians(clamp(degrees,-LIMIT,LIMIT));
    return [point[0] + r*Math.sin(a), point[1] + r*(1-Math.cos(a))];
  }
  // Nearest point on the *visible* circular segment. Monotone x and symmetric
  // y growth give three constraints on the angular interval after plate clipping.
  function arcDistance(x,y,point,r){
    const [px,py]=point;
    const vertical=Math.acos(clamp(1-(HEIGHT-py)/r,-1,1));
    const lo=Math.max(-radians(LIMIT),-vertical,Math.asin(clamp(-px/r,-1,1)));
    const hi=Math.min(radians(LIMIT),vertical,Math.asin(clamp((WIDTH-px)/r,-1,1)));
    const a=clamp(Math.atan2(x-px,py+r-y),lo,hi);
    return Math.hypot(x-px-r*Math.sin(a),y-py-r*(1-Math.cos(a)));
  }
  function arcPath(point, radius) {
    const left = glint(point,radius,-LIMIT), right = glint(point,radius,LIMIT);
    return 'M '+left.map(v=>v.toFixed(4)).join(' ')+' A '+radius+' '+radius+' 0 0 1 '+right.map(v=>v.toFixed(4)).join(' ');
  }
  function engrave(s) {
    const groups = s.layers.map((layer,i) => '<g id="layer-'+i+'" data-radius="'+layer.radius+'">'+
      layer.points.map(p=>'<path d="'+arcPath(p,layer.radius)+'"/>').join('')+'</g>');
    return '<svg xmlns="http://www.w3.org/2000/svg" width="250mm" height="147.5mm" viewBox="0 0 1000 590"><title>Scratch Horizon engraving</title><defs><clipPath id="plate"><rect width="1000" height="590"/></clipPath></defs><g clip-path="url(#plate)" stroke="#242424" stroke-width=".35" fill="none">'+groups.join('')+'</g></svg>';
  }
  function validate(s) {
    const numeric=(v,a,b)=>Number.isFinite(v)&&v>=a&&v<=b;
    if(!s || s.format!=='scratch-horizon/1' || !Array.isArray(s.layers)||s.layers.length!==3 || !numeric(s.angle,-LIMIT,LIMIT) ||
      !['combined','light','grooves'].includes(s.view) || !Array.isArray(s.sequence) || s.sequence.length<2 ||
      s.sequence.length>24 || !s.sequence.every(x=>numeric(x,-LIMIT,LIMIT)) || typeof s.title!=='string' || !s.title.trim() || s.title.length>40)
      throw Error('作品格式、标题或角度序列无效');
    let count=0;
    const layers=s.layers.map((layer,i)=>{
      if(!layer || !numeric(layer.radius,...DEPTHS[i]) || !Array.isArray(layer.points) || (count+=layer.points.length)>9000 ||
        !layer.points.every(p=>Array.isArray(p)&&p.length===3&&numeric(p[0],0,WIDTH)&&numeric(p[1],0,HEIGHT)&&numeric(p[2],0.12,2)))
        throw Error('图层的刻点、深度或数量无效');
      return {radius:layer.radius,points:layer.points.map(p=>p.slice())};
    });
    return {format:s.format,title:s.title,layers,angle:s.angle,view:s.view,sequence:s.sequence.slice()};
  }
  const api={WIDTH,HEIGHT,LIMIT,DEPTHS,radians,clamp,glint,arcDistance,arcPath,engrave,validate};
  if(typeof module==='object' && module.exports) module.exports=api;
  else root.Optics=api;
})(globalThis);
