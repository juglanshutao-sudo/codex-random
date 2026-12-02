(function(scope){
  'use strict';
  const SIZE=8, LIMIT=9;
  const rowset=fn=>Array.from({length:SIZE},(_,y)=>Array.from({length:SIZE},(_,x)=>fn(x,y)?'1':'0').join(''));
  const specimens=[
    ['Herringbone',(x,y)=>(x+(y<4?y:7-y))%4<2],
    ['Fleck',(x,y)=>(x%4===1 && y%4===1)||(x%4===3 && y%4===3)],
    ['Basketweave',(x,y)=>((x>>2)===(y>>2))?y%2===0:x%2===0],
    ['Crosspoint',(x,y)=>(x%4===1 && y%4<3)||(y%4===1 && x%4<3)],
    ['Twill',(x,y)=>(x+y)%8<3],
    ['Windowpane',(x,y)=>x%4===0 || y%4===0],
  ];
  function starter(){
    return {format:'notch-cabinet',version:1,title:'Field Studies',tiles:specimens.map(([name,fn],i)=>({id:'tile-'+(i+1),name,rows:rowset(fn)})),selected:'tile-1',scale:8,rotate:true,shift:true,pair:null};
  }
  function validate(value){
    if(!value || value.format!=='notch-cabinet'||value.version!==1)throw Error('Choose a Notch Cabinet project (version 1).');
    const label=(v,max)=>typeof v==='string'&&v.trim().length>0&&v.length<=max&&!/[\x00-\x1f\x7f]/.test(v);
    if(!label(value.title,48))throw Error('The plate needs a title of 1–48 characters.');
    if(!Array.isArray(value.tiles)||value.tiles.length<2||value.tiles.length>LIMIT)throw Error('A plate must contain 2–9 specimens.');
    const ids=new Set();
    const tiles=value.tiles.map(t=>{
      if(!t || typeof t.id!=='string'||!/^[a-zA-Z0-9_-]{1,64}$/.test(t.id)||ids.has(t.id))throw Error('Each specimen needs a unique ID.');
      if(!label(t.name,28))throw Error('Specimen names must contain 1–28 characters.');
      if(!Array.isArray(t.rows)||t.rows.length!==SIZE||!t.rows.every(r=>typeof r==='string'&&/^[01]{8}$/.test(r)))throw Error('Each master must contain eight rows of eight binary cells.');
      ids.add(t.id); return {id:t.id,name:t.name.trim(),rows:t.rows.slice()};
    });
    if(!ids.has(value.selected)||![1,2,4,8].includes(value.scale)||typeof value.rotate!=='boolean'||typeof value.shift!=='boolean')throw Error('The editor or comparison settings are invalid.');
    let pair=null;
    if(value.pair!==null){
      if(!Array.isArray(value.pair)||value.pair.length!==2||value.pair[0]===value.pair[1]||!value.pair.every(id=>ids.has(id)))throw Error('The comparison pair is missing or invalid.');
      pair=value.pair.slice();
    }
    return {format:value.format,version:1,title:value.title.trim(),tiles,selected:value.selected,scale:value.scale,rotate:value.rotate,shift:value.shift,pair};
  }
  const model={SIZE,LIMIT,starter,validate};
  if(typeof module!=='undefined'&&module.exports)module.exports=model; else scope.Cabinet=model;
})(globalThis);
