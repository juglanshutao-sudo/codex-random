"use strict";
// Teaching objectives and win/loss adjudication have different inputs.
const Lesson = (() => {
  const engine = typeof module !== "undefined" ? require("./engine.js") : Hex;
  function assess(study, move) {
    const {board,turn}=engine.replay(study.base);
    const node=engine.tree(board,turn).find(n=>n.move===move);
    const end=engine.replay(study.base.concat(move)).end;
    const collision=end?.reason==="four" && end.lines.some(line=>line.length===3);
    let passed, reason;
    if(study.id==="cross") {
      passed=!!collision;
      if(passed) reason="这一手同时连成三枚和四枚，四连优先。";
      else if(end?.reason==="four") reason="这一手四连获胜，只在一条轴上成线。请寻找另一轴同时成三的落点。";
      else reason="这一手没有同时形成四连与三连。";
    } else {
      passed=node.score===(study.id==="draw"?0:1);
      reason=passed ? (node.score===0?"这一手能在最佳应对下守和。":"这一手能在最佳应对下保胜。")
                    : (node.reason==="three"?"这一手立即三连自陷。":"对方有应手能从这里取胜。");
    }
    return {node,passed,reason,turn};
  }
  function principal(node) {
    const line=[];
    for(let current=node;current;current=current.replies?engine.preferred(current.replies):null)
      line.push(current.move);
    return line;
  }
  return {assess,principal};
})();
if(typeof module!=="undefined")module.exports=Lesson;
