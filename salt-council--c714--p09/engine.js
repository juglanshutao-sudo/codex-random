(function(root, factory) {
  const api = factory();
  if (typeof module !== "undefined") module.exports = api;
  else root.SaltCouncil = api;
})(globalThis, function() {
  "use strict";
  const works = {
    draw: {name:"Draw salt", site:"Salt pans", desc:"Earn 3 coin. Salt returns to the soil next week."},
    flush: {name:"Irrigate fields", site:"East fields", desc:"Spend 1 coin for 2 grain. Flush salt next week."},
    mend: {name:"Mend levee", site:"West levee", desc:"Spend 1 coin to raise the levee by 3 before the tide."}
  };
  const weather = {
    breeze:{name:"Sea breeze", text:"A calm tide. No change to the harvest.", short:"Calm water"},
    heat:{name:"Dry wind", text:"Dry air cuts this week’s harvest by 1 grain.", short:"Harvest −1"},
    rain:{name:"Soft rain", text:"Rain adds 1 grain and rinses 1 soil salt.", short:"Harvest +1"},
    surge:{name:"Spring tide", text:"The tide wears 2 levee. A levee below 3 floods.", short:"Levee −2"}
  };
  const bound = n => Math.max(0,Math.min(12,n));
  function validateSeed(seed) {
    if (typeof seed !== "string" || !/^[A-Za-z0-9][A-Za-z0-9 -]{0,23}$/.test(seed) || seed !== seed.trim())
      throw new Error("Use 1–24 letters, spaces, numbers or hyphens. Start with a letter or number.");
    return seed.toUpperCase();
  }
  function forecasts(seed) {
    let hash=2166136261;
    for(const char of validateSeed(seed)) hash=Math.imul(hash^char.charCodeAt(0),16777619);
    const bag=["breeze","heat","rain","surge","heat","surge"];
    for(let i=bag.length-1;i>0;i--) {
      hash=(Math.imul(hash,1664525)+1013904223)>>>0;
      const j=Math.floor(hash/4294967296*(i+1));
      [bag[i],bag[j]]=[bag[j],bag[i]];
    }
    return bag;
  }
  function ballots(s) {
    return [
      {name:"Growers",yes:s.grain>=3 && s.soil<=6,reason:"3+ grain and soil salt at 6 or less"},
      {name:"Salt guild",yes:s.coin>=4,reason:"4+ coin in the treasury"},
      {name:"Tidewatch",yes:s.levee>=3,reason:"Levee strength of 3+"}
    ];
  }
  function resolve(s, action, sky, week) {
    if(typeof action !== "string" || !Object.hasOwn(works,action)) throw new Error("Unknown public work.");
    if(action!=="draw" && s.coin<1) throw new Error("The treasury needs 1 coin for that order.");
    const v={...s}, notes=[];
    v.soil=bound(v.soil+v.pending); v.pending=0;
    if(s.pending) notes.push("Last week’s work "+(s.pending>0?"added ":"flushed ")+Math.abs(s.pending)+" soil salt.");
    if(action==="draw"){v.coin=bound(v.coin+3); v.pending=3;}
    if(action==="flush"){v.coin--; v.grain=bound(v.grain+2); v.pending=-3;}
    if(action==="mend"){v.coin--; v.levee=bound(v.levee+3);}
    if(sky==="rain") v.soil=bound(v.soil-1);
    let breach=false;
    if(sky==="surge"){
      breach=v.levee<3; v.levee=bound(v.levee-2);
      if(breach){v.soil=bound(v.soil+2); v.grain=bound(v.grain-2); notes.push("A breach spoiled 2 grain and added 2 soil salt.");}
    }
    const fieldYield=v.soil<=3?3:v.soil<=6?2:v.soil<=9?1:0;
    const harvest=Math.max(0,fieldYield+(sky==="rain"?1:sky==="heat"?-1:0));
    v.grain=bound(v.grain+harvest-2);
    if(week%2===0) v.coin=bound(v.coin-1);
    const votes=ballots(v);
    const ballot=week%2===0 ? votes.filter(b=>b.yes).length : null;
    if(ballot!==null && ballot>=2) v.seals++;
    notes.push("Harvest "+harvest+" grain; households consumed 2."+(week%2===0?" The council levied 1 coin.":""));
    return {week,action,sky,before:s,after:v,harvest,breach,votes,ballot,notes};
  }
  function ending(state, log) {
    if(log.length<6) return null;
    if(state.grain===0) return {win:false,title:"The empty granary",text:"The stores ran dry. The villages move inland before the next planting."};
    if(state.seals<2 || log[5].ballot<2) return {win:false,title:"A broken charter",text:"The final charter needed a majority in the last ballot and at least two seals. The council calls a new steward."};
    if(state.soil+state.pending<=3 && state.grain>=5) return {win:true,title:"A green inheritance",text:"The villages ratify the charter. Fresh channels and a full granary leave the next steward fertile ground."};
    if(state.levee>=5) return {win:true,title:"Keepers of the shore",text:"The charter is sealed. The tidewatch lights its lamps over a shore that will hold another season."};
    return {win:true,title:"The salt accord",text:"The charter passes. Across the basin, families set aside grain and salt for another planting."};
  }
  function replay(seed, actions=[]) {
    seed=validateSeed(seed);
    if(!Array.isArray(actions)||actions.length>6) throw new Error("A season holds up to six orders.");
    const skies=forecasts(seed),log=[];
    let state={grain:5,coin:4,soil:3,levee:4,pending:0,seals:0};
    for(const [i,action] of actions.entries()){
      const turn=resolve(state,action,skies[i],i+1); log.push(turn); state=turn.after;
    }
    return {seed,actions:[...actions],skies,log,state,ending:ending(state,log)};
  }
  function compareOrder(game, week, action) {
    if(!Number.isInteger(week) || week<1 || week>game.actions.length)
      throw new Error("Choose an issued week.");
    if(typeof action !== "string" || !Object.hasOwn(works,action)) throw new Error("Unknown public work.");
    if(game.actions[week-1]===action) throw new Error("Choose a different public work.");
    const actions=game.actions.slice(0,week-1);
    let alternate=replay(game.seed,actions), blocked=null;
    for(let i=week-1;i<game.actions.length;i++){
      const order=i===week-1?action:game.actions[i];
      if(order!=="draw" && alternate.state.coin<1){
        blocked={week:i+1,action:order};
        break;
      }
      actions.push(order);
      alternate=replay(game.seed,actions);
    }
    return {week,action,alternate,blocked};
  }
  function readRecord(data){
    if(!data || data.format!=="salt-council/1" || !Array.isArray(data.actions)) throw new Error("Choose a Salt Council v1 season JSON.");
    return replay(data.seed,data.actions);
  }
  const record = game => ({format:"salt-council/1",seed:game.seed,actions:[...game.actions]});
  return {works,weather,forecasts,ballots,resolve,replay,readRecord,record,compareOrder};
});
