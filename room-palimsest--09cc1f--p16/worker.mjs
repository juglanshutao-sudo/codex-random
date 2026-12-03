import {original,generations,response,ROOMS,RATE,STOPS} from './dsp.mjs';
import {decodeWav,spectrogram} from './media.mjs';
self.onmessage=({data})=>{
  try{
    const source=data.bytes?decodeWav(data.bytes):original();
    const gens=generations(source,response(ROOMS[data.room])),horizon=source.length+2*RATE;
    const series=STOPS.map(g=>({g,samples:gens.get(g),plot:spectrogram(gens.get(g),horizon)}));
    self.postMessage({series,horizon},series.flatMap(q=>[q.samples.buffer,q.plot.values.buffer]));
  }catch(error){self.postMessage({error:error.message});}
};
