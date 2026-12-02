(function(scope){
  'use strict';
  const engine=typeof module!=='undefined' && module.exports ? require('./core.js') : scope.Notch;
  function build(project){
    const tiles=project.tiles.map(({id,name,rows})=>({id,name,rows:rows.slice()}));
    const pairs=[];
    const index=new Map();
    for(let i=0;i<tiles.length;i++)for(let j=i+1;j<tiles.length;j++){
      const pair={left:tiles[i].id,right:tiles[j].id,samples:[]};
      index.set(i+','+j,pair);pairs.push(pair);
    }
    const scales=[8,4,2,1];
    for(const size of scales){
      for(const result of engine.collection(tiles,size,project.rotate,project.shift)){
        const {a,b}=result;
        index.get(result.i+','+result.j).samples.push({units:result.units,a:[a.dx,a.dy],b:[b.turn,b.dx,b.dy]});
      }
    }
    const summary=scales.map((size,k)=>{
      const nearest=pairs.reduce((first,p)=>p.samples[k].units<first.samples[k].units?p:first);
      const collisions=pairs.filter(p=>p.samples[k].units===0);
      const losses=collisions.filter(p=>p.samples[0].units>0);
      const example=losses.length?losses.reduce((first,p)=>p.samples[0].units>first.samples[0].units?p:first):nearest;
      return {size,minimumUnits:nearest.samples[k].units,collisionCount:collisions.length,scaleOnlyCount:losses.length,
        example:[example.left,example.right],nativeUnits:example.samples[0].units,exampleUnits:example.samples[k].units};
    });
    return {format:'notch-cabinet-scale-report',version:1,title:project.title,rotate:project.rotate,shift:project.shift,
      scales,denominator:64,witnessConvention:'a=[dx,dy], b=[clockwise quarter turns,dx,dy]; wrap right/down before box averaging',
      tiles,pairs,summary};
  }
  if(typeof module!=='undefined' && module.exports)module.exports={build};
  else scope.ScaleReport={build};
})(globalThis);
