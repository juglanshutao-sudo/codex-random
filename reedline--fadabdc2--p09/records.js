"use strict";
const RecordBook = (() => {
  const format = "reedline/1";
  function text(e, move) {
    return e.name(move.from)+"-"+e.name(move.to)+move.mode;
  }
  function label(e, side, move) {
    const name = {A:"Approach", W:"Withdraw", P:"Slide"}[move.mode];
    const taken = move.taken.length ? "took "+move.taken.map(e.name).join(", ") : "quiet step";
    return (side===1 ? "Ivory" : "Basalt")+" · "+e.notation(move)+" · "+name+" · "+taken;
  }
  function pack(e, edition, history) {
    const turns = [];
    for (const frame of history.slice(1)) {
      if (!turns.length || turns.at(-1).complete) turns.push({steps:[], complete:false});
      const turn = turns.at(-1);
      turn.steps.push(text(e, frame.move));
      turn.complete = frame.complete;
    }
    return {format,edition,turns};
  }
  function replay(e, editions, data) {
    if (data?.format!==format) throw Error("Unsupported record format.");
    const edition=editions.find(x=>x.id===data.edition);
    if (!edition) throw Error("Unknown board edition.");
    // Each capture removes at least one stone. At most 79 quiet turns can intervene
    // before a capture without triggering this edition's 80-quiet-turn draw.
    if (!Array.isArray(data.turns) || data.turns.length>3600) throw Error("Invalid turn list.");
    let board=edition.light ? e.position(edition.light,edition.dark) : e.opening();
    let side=1, quiet=0, outcome="";
    const frames=[{board,label:"Opening position · Ivory to play.",path:[]}];
    const repeats=new Map([[board.join(",")+"/1",1]]);
    for (const [i,turn] of data.turns.entries()) {
      const invalid=reason=>{throw Error("Turn "+(i+1)+": "+reason+".");};
      if (outcome) invalid("the game has already ended");
      if (!turn || typeof turn.complete!=="boolean" || !Array.isArray(turn.steps) ||
          turn.steps.length<1 || turn.steps.length>22) invalid("invalid step list");
      if (!turn.complete && i<data.turns.length-1) invalid("unfinished turn before another turn");
      let chain=null, move=null;
      for (const [j,step] of turn.steps.entries()) {
        if (typeof step!=="string" || !/^[a-i][1-5]-[a-i][1-5][AWP]$/.test(step)) invalid("invalid step "+(j+1));
        if (move && !move.taken.length) invalid("a quiet turn has only one step");
        move=e.moves(board,side,chain).find(candidate=>text(e,candidate)===step);
        if (!move) invalid("illegal step "+(j+1)+" ("+step+")");
        board=e.advance(board,move);
        chain=e.follow(chain,move);
        frames.push({board,label:label(e,side,move),path:chain.path});
      }
      if (!board.includes(-side)) outcome=edition.light ? "Study solved" : (side===1?"Ivory":"Basalt")+" wins";
      if (!turn.complete) {
        if (outcome || !move.taken.length || !e.moves(board,side,chain).length) invalid("the turn has already finished");
        continue;
      }
      if (outcome) continue;
      if (edition.light) {outcome="Study incomplete";continue;}
      const next=e.finishFullTurn(board,side,quiet,move.taken.length>0,repeats);
      side=next.side;quiet=next.quiet;outcome=next.outcome;
    }
    return {edition,frames,outcome:outcome||"Unfinished record"};
  }
  return {pack,replay,label};
})();
if (typeof module!=="undefined") module.exports=RecordBook;
