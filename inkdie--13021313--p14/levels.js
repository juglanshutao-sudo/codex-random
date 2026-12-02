'use strict';
const Plates = [
  {id:'register',name:'First register',edition:'Single ink',start:[0,2],map:['#...#','.....','.r...','#...#'],goals:[{x:3,y:1,face:3,color:'r'}],limit:12},
  {id:'counter',name:'Counterprint',edition:'Two inks',start:[0,1],map:['...#','.r..','..b.'],goals:[{x:3,y:1,face:3,color:'r'},{x:1,y:2,face:2,color:'b'}],limit:23},
  {id:'overprint',name:'Overprint',edition:'Face overwrite',start:[0,1],map:['...#','.r..','..b.'],goals:[{x:2,y:1,face:3,color:'r'},{x:1,y:2,face:3,color:'b'}],limit:22},
  {id:'edition',name:'Final edition',edition:'Three impressions',start:[0,1],map:['#...','.r..','..b#'],goals:[{x:0,y:2,face:3,color:'r'},{x:2,y:0,face:2,color:'b'},{x:3,y:1,face:3,color:'b'}],limit:31}
];
if(typeof module!=='undefined')module.exports=Plates;
