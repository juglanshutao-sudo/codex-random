import {pack,replay,status,unpack} from "./engine.mjs";

const currentKey="carouselShift.v2.current";
const scorePrefix="carouselShift.v2.score.";
const scoreKey=(level,length)=>scorePrefix+level.id+"."+length;

// Each (chapter, score) has its own slot. Writers with different scores never
// contend. Writers tied on score may substitute an equally short winning route.
export function records(levels, storage) {
  const best={};
  let available=Boolean(storage);
  function read(key){
    try{return storage?.getItem(key);}
    catch{available=false;return null;}
  }
  function write(key,value){
    try{storage?.setItem(key,value);}
    catch{available=false;}
  }
  function remember(level,route){
    if(typeof route!=="string")return false;
    try{if(status(level,replay(level,route))!=="won")return false;}
    catch{return false;}
    if(!best[level.id] || route.length<best[level.id].length)best[level.id]=route;
    return true;
  }
  function add(level,route){
    if(remember(level,route))write(scoreKey(level,route.length),route);
  }
  function receive(key,value){
    if(typeof key!=="string"||!key.startsWith(scorePrefix)||typeof value!=="string")return false;
    const [id,length]=key.slice(scorePrefix.length).split(".");
    const level=levels.find(l=>l.id===id);
    return Boolean(level && key===scoreKey(level,value.length) && String(value.length)===length && remember(level,value));
  }
  for(const level of levels){
    const limit=Math.max(...level.bags.map(b=>b.due));
    for(let length=1;length<=limit;length++){
      const key=scoreKey(level,length);
      receive(key,read(key));
    }
  }
  let legacy;
  try{legacy=JSON.parse(read("carouselShift.v1"));}catch{}
  if(legacy?.best){
    for(const level of levels){
      const route=legacy.best[level.id];
      if(typeof route==="string" && (!best[level.id]||route.length<best[level.id].length))add(level,route);
    }
  }
  let initial={index:0,route:""};
  for(const candidate of [read(currentKey),legacy?.current]){
    try{initial=unpack(levels,candidate);break;}catch{}
  }
  return {best,initial,add,receive,get available(){return available;},
    save(level,route){write(currentKey,pack(level,route));}};
}
