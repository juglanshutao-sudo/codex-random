(function(root){
  const puzzles = [
    {name:'封住最后一班', goal:'找一条线，让对手下一手必败。', moves:'DF AF AC AB CF AE BC CD CE DE'},
    {name:'隔岸换灯', goal:'找到唯一能保胜的第一手。', moves:'AD BF CE CD BD CF BE DE AE'},
    {name:'延长夜航', goal:'朱方已无法保胜。尽可能推迟自己的闭合。', moves:'BD CE AB DE BE AF EF BC CF DF'}
  ].map(p=>({...p,moves:p.moves.split(' ')}));
  if(typeof module !== 'undefined' && module.exports) module.exports=puzzles; else root.Puzzles=puzzles;
})(globalThis);
