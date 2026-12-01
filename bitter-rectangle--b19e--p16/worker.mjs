import {analyze,bite,coord,safeMoves,strategy} from './engine.mjs';
self.onmessage=({data:{id,action,rows}})=>{
  try {
    if(action==='certificate'){
      self.postMessage({id,value:strategy(rows)}); return;
    }
    const here=analyze(rows);
    if(action==='hint'){
      const examined=here.win?bite(rows,here.move):rows;
      here.replies=safeMoves(examined).map(move=>{
        const child=analyze(bite(examined,move));
        return [coord(move),child.move?coord(child.move):null];
      });
    }
    self.postMessage({id,value:here});
  } catch(error){ self.postMessage({id,error:error.message}); }
};
