/* Ordered exhibition files contain only opened editions. */
(function(scope){
  'use strict';
  const M=scope.PortModel||require('./model.js');
  const format='port-of-masks-procession',limit=3;
  const empty=()=>({format,version:1,editions:[]});
  function opened(value){
    const d=M.restore(JSON.stringify(value));
    if(d.stage!=='revealed')throw Error('Finish and unfold each mask before exhibiting it.');
    return d;
  }
  function add(wall,items){
    const editions=wall.editions.map(opened);
    for(const item of items){
      const next=opened(item);
      if(editions.some(d=>JSON.stringify(d)===JSON.stringify(next)))throw Error('This exact drawing is already on the wall.');
      editions.push(next);
    }
    if(editions.length>limit)throw Error('One sheet holds three masks. Remove a mask before adding another.');
    return {...empty(),editions};
  }
  function read(raw){
    if(typeof raw!=='string'||raw.length>11000000)throw Error('Wall file is too large.');
    let obj;
    try{obj=JSON.parse(raw);}catch{throw Error('Invalid wall JSON.');}
    if(!obj||obj.format!==format||obj.version!==1||!Array.isArray(obj.editions)||obj.editions.length>limit)throw Error('Unrecognised workshop wall.');
    return add(empty(),obj.editions);
  }
  function shift(wall,from,direction){
    const to=from+direction;
    if(!Number.isInteger(from)||![-1,1].includes(direction)||from<0||from>=wall.editions.length||to<0||to>=wall.editions.length)return wall;
    const editions=[...wall.editions];[editions[from],editions[to]]=[editions[to],editions[from]];
    return {...wall,editions};
  }
  const api={empty,add,read,shift,limit};
  if(typeof module==='object'&&module.exports)module.exports=api;else scope.PortWall=api;
})(globalThis);
