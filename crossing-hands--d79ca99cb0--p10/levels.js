(function (root) {
  "use strict";
  const level=(name,note,start,routes,moves,par) => ({
    name,note,start,routes,deck:moves.map(move=>({move})),par
  });
  const levels=[
    level("First crossing","Find the handoff that puts the letter on stop 02.",[0,5],[[2],[4]],[[1,2],[3,3],[2,4]],2),
    level("Overnight express","The long sweep can carry a courier past the same hand twice.",[0,7],[[5],[8]],[[5,3],[4,1],[8,8],[3,4],[1,3]],3),
    level("Return to sender","Stamp the letter at 00 before dropping it at 05.",[0,9],[[0,5],[10]],[[5,3],[2,4],[8,8],[3,4],[4,1],[3,2]],4),
    level("The double shift","Both items need a stamp before their final stop.",[2,8],[[3,1],[11,4]],[[5,3],[2,1],[1,3],[1,2],[8,8],[3,4],[3,2]],5),
    level("Last collection","Two stamps per item. The order on each delivery slip is binding.",[1,7],[[2,1,0],[7,8,11]],[[1,3],[5,3],[4,1],[3,2],[2,4],[3,4],[8,8]],6)
  ];
  root.Routes=levels;
  if (typeof module!=="undefined") module.exports=levels;
})(globalThis);
