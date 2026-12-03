(function(root) {
  "use strict";
  const scenarios = {
    needle: {title:"针眼",mark:"残局 01",note:"中央的两条走廊只容一枚骨牌。找出横方唯一的制胜手。",start:[["p",11,12],["p",2,7],["p",23,24],["p",10,15],["p",18,19],["p",17,22],["p",0,1],["p",9,14]]},
    reserve: {title:"慢一拍",mark:"残局 02",note:"两处空位都能落子，转轴也还在手。只有一步能守住胜势。",start:[["p",18,19],["p",10,15],["p",2,3],["p",8,13],["p",20,21],["p",1,6],["p",22,23],["p",0,5]]},
    last: {title:"绝处",mark:"残局 03",note:"横向空位已经用尽。寻找一个转轴支点，让机器先停手。",start:[["p",17,18],["p",16,21],["p",22,23],["p",5,10],["p",0,1],["r",10,11],["p",13,14],["p",3,8],["p",6,7],["p",15,20]]},
    open: {title:"空盘对弈",mark:"自由局",note:"从空盘开始。你先手横放，机器竖放，每方各有一次转轴。",start:[]}
  };
  const E = typeof module!=="undefined" && module.exports ? require("./engine.js") : root.Hinge;
  const base = id => scenarios[id].start.reduce(E.play,E.fresh());
  const stateAt = (id,line,n) => line.slice(0,n).reduce(E.play,base(id));
  function decode(text) {
    if (typeof text!=="string" || text.length>10000) throw Error("棋谱超过 10,000 字符");
    let d;
    try {d=JSON.parse(text);} catch {throw Error("请输入完整的 JSON 棋谱");}
    if (!d || d.format!=="one-hinge/1" || typeof d.stage!=="string" || !Object.hasOwn(scenarios,d.stage) || !Array.isArray(d.moves) || d.moves.length>14)
      throw Error("无法识别棋谱版本、棋局或步数");
    let state=base(d.stage);
    d.moves.forEach((m,i)=>{
      try {state=E.play(state,m);} catch {throw Error("第 "+(i+1)+" 手不合法，请核对原谱");}
    });
    return {stage:d.stage,moves:d.moves};
  }
  const encode=(stage,moves)=>JSON.stringify({format:"one-hinge/1",stage,moves});
  const api={scenarios,base,stateAt,decode,encode};
  if (typeof module!=="undefined" && module.exports) module.exports=api;
  else root.Book=api;
})(globalThis);
