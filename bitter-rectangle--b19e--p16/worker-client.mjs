import {solve} from './solver.mjs';

let worker,serial=0,local=false;
const pending=new Map();
function failed(instance){
  if(worker!==instance)return;
  worker=null;
  instance.terminate();
  for(const job of pending.values()){clearTimeout(job.timer);job.reject(Error('Solver unavailable'));}
  pending.clear();
}
function connect(){
  const instance=new Worker(new URL('./worker.mjs',import.meta.url),{type:'module'});
  worker=instance;
  instance.onerror=event=>{event.preventDefault();failed(instance);};
  instance.onmessageerror=()=>failed(instance);
  instance.onmessage=({data})=>{
    const job=pending.get(data.id);if(!job||worker!==instance)return;
    clearTimeout(job.timer);pending.delete(data.id);
    data.error?job.reject(Error(data.error)):job.resolve(data.value);
  };
  return instance;
}
export function useLocal(){local=true;}
export async function ask(action,rows){
  if(local)return solve(action,rows);
  const instance=worker??connect();
  return new Promise((resolve,reject)=>{
    const id=++serial,timer=setTimeout(()=>failed(instance),8000);
    pending.set(id,{resolve,reject,timer});
    try{instance.postMessage({id,action,rows});}catch{failed(instance);}
  });
}
