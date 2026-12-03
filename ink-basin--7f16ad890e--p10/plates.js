// Three authored clusters, built by hand from actual operations.
(function (scope) {
  const steps=[];
  const colors=Ink.PALETTE.map(p=>p[1]);
  function rings(x,y,layers) {
    for (const [ox,oy,r,c] of layers)
      steps.push({type:"drop", x:x+ox,y:y+oy,radius:r,color:colors[c]});
  }
  function comb(x,y,endX,endY,teeth,pitch) {
    steps.push({type:"comb",x,y,endX,endY,teeth,pitch});
  }
  rings(315,310,[[0,0,197,0],[20,-14,172,2],[-13,8,160,0],[-10,12,150,4],[17,-4,142,3],[5,2,128,5],[-8,7,100,0],[0,0,81,1]]);
  rings(706,151,[[0,0,154,0],[-6,-12,126,1],[0,-13,96,5],[5,-18,87,3],[0,-5,67,4],[4,8,57,0],[-7,1,45,2]]);
  rings(670,530,[[0,0,115,1],[6,-9,93,0],[-3,0,81,5],[-5,2,68,3],[1,6,55,4],[0,0,45,0]]);
  comb(300,380,446,345,7,93);
  comb(620,280,570,394,5,96);
  comb(291,284,374,388,3,70);
  scope.TIDE={format:"ink-basin",version:1,title:"潮眼",steps};
})(globalThis);
