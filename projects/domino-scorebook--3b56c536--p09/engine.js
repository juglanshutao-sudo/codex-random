/* Domino Scorebook • deterministic rules and exhaustive continuation search */
(() => {
  "use strict";
  const boards = [
    {id:"opening", name:"Opening hand", topic:"Matching", lesson:"Match a bone to either open end. Watch which neighbor turns down.", seed:[2,2], rack:[[2,4],[3,3],[4,6],[0,5],[2,5]]},
    {id:"crosscurrent", name:"Crosscurrent", topic:"Sacrifice", lesson:"The same bone fits both ends. Choose which neighbor to keep.", seed:[1,1], rack:[[2,5],[3,3],[2,6],[1,6],[5,5],[4,6],[1,5]]},
    {id:"long-game", name:"The long game", topic:"Foresight", lesson:"Look past the richest opening. Equal ends can pay off several turns later.", seed:[2,4], rack:[[4,4],[0,5],[2,2],[2,6],[0,4],[2,3],[6,6],[5,5],[2,5]]}
  ];
  const letter = i => String.fromCharCode(65+i);
  const pair = (i,side) => ({tile:letter(i), side});
  function start(board) {
    return {board, chain:[{tile:"seed", pips:[...board.seed]}], slots:board.rack.map(()=>"live"), history:[], score:0};
  }
  function ends(state) {
    return [state.chain[0].pips[0], state.chain.at(-1).pips[1]];
  }
  function preview(state, move) {
    if (!move || typeof move.tile !== "string" || !/^[A-I]$/.test(move.tile) || !["L","R"].includes(move.side)) throw Error("Use a rack letter and side L or R.");
    const i = move.tile.charCodeAt(0)-65;
    if (i >= state.slots.length) throw Error("Unknown tile "+move.tile+".");
    if (state.slots[i] !== "live") throw Error("Tile "+move.tile+" is "+state.slots[i]+".");
    const left = move.side === "L";
    const [l,r] = ends(state);
    const required = left ? l : r;
    const [a,b] = state.board.rack[i];
    if (a!==required && b!==required) throw Error("Tile "+move.tile+" needs a "+required+" for this end.");
    const exposed = a===required ? b : a;
    const bonus = exposed === (left ? r : l) ? 3 : 0;
    let burned = null;
    for (let k=1;k<state.slots.length;k++) {
      const n = state.slots.length;
      const j = (i+(left?k:-k)+n)%n;
      if (state.slots[j]==="live") {burned=letter(j);break;}
    }
    return {...pair(i,move.side),burned,gain:1+exposed+bonus,bonus,exposed,pips:left?[exposed,required]:[required,exposed]};
  }
  function moves(state) {
    const result=[];
    const [l,r]=ends(state);
    state.slots.forEach((status,i)=>{
      if(status!=="live") return;
      const tile=state.board.rack[i];
      if(tile.includes(l)) result.push(preview(state,pair(i,"L")));
      if(tile.includes(r)) result.push(preview(state,pair(i,"R")));
    });
    return result;
  }
  function play(state,move) {
    const info=preview(state,move);
    const slots=state.slots.slice();
    slots[info.tile.charCodeAt(0)-65]="played";
    if(info.burned) slots[info.burned.charCodeAt(0)-65]="burned";
    const tile={tile:info.tile,pips:info.pips};
    const chain=info.side==="L"?[tile,...state.chain]:[...state.chain,tile];
    return {...state,chain,slots,history:[...state.history,info],score:state.score+info.gain};
  }
  function solve(state) {
    let best={score:state.score,line:[]};
    for(const move of moves(state)){
      const candidate=solve(play(state,move));
      if(candidate.score>best.score) best={score:candidate.score,line:[{tile:move.tile,side:move.side},...candidate.line]};
    }
    return best;
  }
  function compareMoves(state) {
    const branches=moves(state).map(move=>({
      ...move, best:solve(play(state,move)).score
    }));
    const ceiling=branches.reduce((highest,row)=>Math.max(highest,row.best),state.score);
    return branches.map(row=>({...row,loss:ceiling-row.best}));
  }
  function replay(board,route) {return route.reduce(play,start(board));}
  function readReplay(text) {
    let doc;
    try {doc=JSON.parse(text);} catch {throw Error("Enter valid JSON.");}
    if (!doc || doc.version!==1) throw Error("Unsupported replay version.");
    const board=boards.find(b=>b.id===doc.board);
    if(!board) throw Error("Unknown chapter.");
    if(!Array.isArray(doc.moves)||doc.moves.length>board.rack.length) throw Error("Invalid move list.");
    let state=start(board);
    doc.moves.forEach((move,n)=>{
      try {state=play(state,move);} catch(error){throw Error("Move "+(n+1)+": "+error.message);}
    });
    return state;
  }
  function writeReplay(state) {
    return JSON.stringify({version:1,board:state.board.id,moves:state.history.map(({tile,side})=>({tile,side}))});
  }
  const api={boards,letter,start,ends,preview,moves,play,solve,compareMoves,replay,readReplay,writeReplay};
  if(typeof module!=="undefined" && module.exports) module.exports=api;
  else globalThis.Domino=api;
})();
