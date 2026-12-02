import {solve} from './solver.mjs';
self.onmessage=({data:{id,action,rows}})=>{
  try{self.postMessage({id,value:solve(action,rows)});}
  catch(error){self.postMessage({id,error:error.message});}
};
