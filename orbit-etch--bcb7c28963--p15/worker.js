import {trace,expose} from './engine.js';
let cache = {};
self.onmessage = ({data:{p,width,height,job}}) => {
  try{
    const key = JSON.stringify([p.maps,p.weights,p.bounds,p.seed,p.density,width,height]);
    if(key!==cache.key) cache = {key,result:trace(p,width,height)};
    const {hits,visits,edges,samples,inside} = cache.result;
    const {pixels,filled} = expose(p,hits);
    self.postMessage({pixels,width,height,visits,edges,samples,inside,filled,job},[pixels.buffer]);
  }catch(e){ self.postMessage({job,error:e.message}); }
};
