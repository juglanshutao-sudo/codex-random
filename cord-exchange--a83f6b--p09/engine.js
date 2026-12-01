/* Cord Exchange · original fictional local exchange. Browser + Node shared reducer. */
(function (root) {
  "use strict";
  const stations = [
    ["01", "Post Office"], ["02", "Bakery"], ["03", "Station"],
    ["04", "Hotel"], ["05", "Florist"], ["06", "Printworks"]
  ];
  // Arrival, caller, requested subscriber, patience, conversation length.
  const shifts = [
    {name: "Morning desk", subtitle: "Training shift", calls: [[0,0,3,7,2],[3,1,5,8,2],[8,4,3,9,3]]},
    {name: "Market rush", subtitle: "Busy shift", calls: [[0,2,5,7,3],[1,4,1,7,3],[4,0,5,10,2],[8,3,1,9,3],[13,2,4,9,2],[15,5,0,10,3]]},
    {name:"Closing bell", subtitle:"Dispatch challenge", calls:[[0,0,2,11,2],[0,2,3,3,1],[4,4,3,11,2],[8,1,0,12,2]]}
  ];
  const name = i => stations[i][1];
  function start(shift = 0) {
    if (!shifts[shift]) throw Error("Unknown shift");
    const calls = shifts[shift].calls.map(([at,from,to,patience,length],id) => ({
      id, at, from, to, patience, length, stage:"queued", circuit:null, due:null, until:null, retries:0
    }));
    const s = {shift, beat:0, calls, actions:[], events:[]};
    arrivals(s);
    return s;
  }
  function lock(s, port) {
    return s.calls.find(c => !["queued","done","missed"].includes(c.stage) &&
      (c.from === port || (c.to === port && !["calling","heard"].includes(c.stage))));
  }
  function log(s, message) { s.events.push([s.beat, message]); }
  function arrivals(s) {
    for (const c of s.calls) {
      if (c.stage === "queued" && c.at <= s.beat && !lock(s,c.from)) {
        c.stage="calling"; c.due=s.beat+c.patience;
        log(s, name(c.from)+(c.retries ? " is calling back." : " signals the desk."));
      }
    }
  }
  function tick(s) {
    s.beat++;
    for (const c of s.calls) {
      if (["calling","heard","patched"].includes(c.stage) && c.due <= s.beat) {
        c.circuit=null; c.due=null;
        if (c.retries === 0) {
          c.stage="queued"; c.retries=1; c.at=s.beat+3;
          log(s, name(c.from)+" hung up. One callback in three beats.");
        } else {
          c.stage="missed"; log(s, name(c.from)+" abandoned the call.");
        }
      } else if (c.until === s.beat) {
        c.until=null;
        if (c.stage==="ringing") {
          c.stage="talking"; c.until=s.beat+c.length;
          log(s,name(c.to)+" answered.");
        } else if (c.stage==="talking") {
          c.stage="oneDown"; c.until=s.beat+1;
          log(s,name(c.from)+" hung up. The other end is still on line.");
        } else if (c.stage==="oneDown") {
          c.stage="clear"; log(s,name(c.to)+" hung up. Clear the cord.");
        }
      }
    }
    arrivals(s);
  }
  const finished = s => s.calls.every(c => ["done","missed"].includes(c.stage));
  const freePair = s => [0,1].find(pair => !s.calls.some(c=>c.circuit===pair));
  function move(state,action) {
    const fail = error => ({state,error});
    if (finished(state)) return fail("Shift complete.");
    if (!action || typeof action !== "object") return fail("Unknown operation.");
    const s = JSON.parse(JSON.stringify(state));
    const c = s.calls.find(item => item.id===action.call);
    const pair = freePair(s);
    const requireCall = stage => c && c.stage===stage;
    switch(action.type) {
      case "answer":
        if (!requireCall("calling")) return fail("Choose a signaling caller.");
        if (pair===undefined) return fail("Both cord pairs are occupied. Clear a finished call first.");
        c.stage="heard"; c.circuit=pair;
        log(s,"Answered "+name(c.from)+". Requested "+name(c.to)+".");
        break;
      case "patch":
        if (!requireCall("heard")) return fail("Answer the caller before patching.");
        if (action.port!==c.to) return fail("Wrong subscriber. Requested "+name(c.to)+".");
        if (lock(s,c.to)) return fail(name(c.to)+" is busy. Attend another call or wait for the line.");
        c.stage="patched"; log(s,"Patched "+name(c.from)+" to "+name(c.to)+".");
        break;
      case "ring":
        if (!requireCall("patched")) return fail("Patch the requested subscriber first.");
        c.stage="ringing"; c.due=null; c.until=s.beat+2; log(s,"Rang "+name(c.to)+".");
        break;
      case "clear":
        if (!requireCall("clear")) return fail("Wait for both parties to hang up before clearing.");
        c.stage="done"; c.circuit=null; log(s,"Cleared "+name(c.from)+"’s call.");
        break;
      case "wait":
        break;
      default: return fail("Unknown operation.");
    }
    s.actions.push(action); tick(s);
    return {state:s,error:null};
  }
  function replay(shift,actions) {
    if (!Array.isArray(actions)) throw Error("Invalid action record");
    let state=start(shift);
    for(const action of actions) {
      const result=move(state,action);
      if(result.error) throw Error(result.error);
      state=result.state;
    }
    return state;
  }
  const api={stations,shifts,start,lock,freePair,finished,move,replay};
  if(typeof module==="object" && module.exports) module.exports=api;
  else root.Exchange=api;
})(globalThis);
