(function (global) {
  'use strict';
  const WIDTH = 192, HEIGHT = 108;
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  function encode(pins) { return btoa(String.fromCharCode(...pins)); }
  function decode(text) { return Uint8Array.from(atob(text), c => c.charCodeAt(0)); }
  const integer = Number.isInteger;
  function loadScene(raw) {
    if (raw.format !== 'dusk-pins/1' || raw.width !== WIDTH || raw.height !== HEIGHT ||
        !integer(raw.frames) || raw.frames < 1 || raw.frames > 720 || !integer(raw.fps) ||
        raw.fps < 1 || raw.fps > 30 || typeof raw.title !== 'string' || raw.title.length > 120)
      throw Error('Unsupported scene header.');
    function ordered(keys) {
      return Array.isArray(keys) && keys.length && keys.length <= raw.frames && keys[0].frame === 0 &&
        keys.every((k,i) => k && integer(k.frame) && k.frame >= 0 && k.frame < raw.frames && (!i || k.frame > keys[i-1].frame));
    }
    if (![raw.relief,raw.lights,raw.shots].every(ordered)) throw Error('Tracks must start at zero and advance by whole frames.');
    if (raw.lights.some(k => !Number.isFinite(k.tilt) || Math.abs(k.tilt)>70)) throw Error('Lamp tilt must be within ±70°.');
    if (raw.shots.length>24 || raw.shots.some(k => typeof k.title!=='string' || k.title.length>100 || typeof k.note!=='string' || k.note.length>300))
      throw Error('Provide at most 24 shots with short text.');
    const relief=raw.relief.map(k => {
      if (!['hold','linear'].includes(k.blend) || typeof k.pins!=='string' || k.pins.length !== Math.ceil(WIDTH*HEIGHT/3)*4)
        throw Error('Invalid relief key.');
      const pins=decode(k.pins);
      if (pins.length!==WIDTH*HEIGHT) throw Error('Wrong pin count.');
      return {frame:k.frame,blend:k.blend,pins};
    });
    return {...raw,relief};
  }
  function saveScene(scene) { return JSON.stringify({...scene,relief:scene.relief.map(k=>({...k,pins:encode(k.pins)}))}); }
  function interval(keys, frame) {
    const next=keys.findIndex(k=>k.frame>frame);
    const a=keys[next<0?keys.length-1:next-1], b=next<0?a:keys[next];
    return [a,b,a===b?0:(frame-a.frame)/(b.frame-a.frame)];
  }
  function sample(scene,frame) {
    const [a,b,t]=interval(scene.relief,frame), [l,m,u]=interval(scene.lights,frame);
    const pins=(a.blend==='linear' && t>0)?Uint8Array.from(a.pins,(h,i)=>Math.round(h+(b.pins[i]-h)*t)):a.pins;
    return {pins, tilt:l.tilt+(m.tilt-l.tilt)*u,shot:interval(scene.shots,frame)[0]};
  }
  function setKey(track, key) {
    const i=track.findIndex(k=>k.frame>=key.frame);
    if(i<0) track.push(key);
    else if(track[i].frame===key.frame) track[i]=key;
    else track.splice(i,0,key);
  }
  // Incoming horizontal rays also advance one row per five columns on the plate.
  // Each sample is an upstream tip projected down to the receiver column.
  function envelope(pins,w,h,rate,drift=.2) {
    const result=new Float32Array(w*h);
    if(Math.abs(rate)<.02) return result;
    const sign=Math.sign(rate), decay=1/Math.abs(rate);
    for(let d=1;d<8*Math.abs(rate);d++){
      const dx=d*sign,dy=Math.round(d*drift),fall=d*decay;
      for(let y=Math.max(0,dy);y<h+Math.min(0,dy);y++){
        const row=y*w, source=(y-dy)*w-dx;
        for(let x=Math.max(0,dx);x<w+Math.min(0,dx);x++){
          const incoming=pins[source+x]*(8/255)-fall;
          if(incoming>result[row+x]) result[row+x]=incoming;
        }
      }
    }
    return result;
  }
  function render(pins, tilt, mode='exposure') {
    const img=new Uint8ClampedArray(pins.length*4);
    const cast=mode==='exposure'?envelope(pins,WIDTH,HEIGHT,Math.tan(tilt*Math.PI/180)):null;
    for(let i=0;i<pins.length;i++){
      const h=pins[i]/255;
      const shade=cast?clamp(cast[i]/6,0,1):0;
      // Exposed tips and shadowed ground are two separate receiver surfaces.
      const dark=cast ? .82*Math.pow(shade,.68)+.13*clamp((cast[i]-h*8)/4,0,1) : 1-h;
      const grain=cast?(((i*113+(i%WIDTH)*31)%19)/19-.5)*6:0;
      const light=[246,220,171],ink=[44,28,43];
      for(let k=0;k<3;k++) img[i*4+k]=cast?(light[k]+(ink[k]-light[k])*dark+grain):Math.round(h*255);
      img[i*4+3]=255;
    }
    return img;
  }
  function stroke(pins,x,y,radius,tool) {
    for(let yy=Math.max(0,y-radius);yy<=Math.min(HEIGHT-1,y+radius);yy++){
      for(let xx=Math.max(0,x-radius);xx<=Math.min(WIDTH-1,x+radius);xx++){
        const dist=Math.hypot(xx-x,yy-y);
        if(dist>radius || (tool==='rake' && Math.abs(yy-y)%3===1)) continue;
        const n=yy*WIDTH+xx, step=Math.round(58*(1-.65*dist/radius));
        pins[n]=clamp(pins[n]+(tool==='lower'?-step:step),0,255);
      }
    }
  }
  const api={WIDTH,HEIGHT,loadScene,saveScene,sample,setKey,envelope,render,stroke,interval};
  if(typeof module!=='undefined') module.exports=api;
  else global.PinFilm=api;
})(globalThis);
