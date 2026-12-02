import {trace,expose,topology} from './engine.js';
let cache = {};
self.onmessage = ({data:{p,width,height,job,layer=-1}}) => {
  try{
    const key = JSON.stringify([p.maps,p.weights,p.bounds,p.seed,p.density,width,height,layer]);
    if(key!==cache.key) cache = {key,result:trace(p,width,height,layer)};
    const {hits,visits,edges,samples,inside,layerInside} = cache.result;
    const {pixels,filled} = expose(p,hits);
    self.postMessage({pixels,width,height,visits,edges,samples,inside,layerInside,filled,job,...topology(p.weights)},[pixels.buffer]);
  }catch(e){ self.postMessage({job,error:e.message}); }
};
