/* Deterministic shared rules for the browser and the headless checker. */
const Courier = (() => {
  const chapters = [
    {name:"The Sorting Room", hint:"Walk north to the A switch, then record an echo. Its last position will hold the switch while you cross gate A.", rows:["#########","##a######","##.######","#.S..A.D#","#########"], slots:1, cap:12},
    {name:"Return Post", hint:"B is beyond gate A. Record a second tape there while your first echo keeps A open.", rows:["###########","##a###b####","##.###.####","#.S.A...BD#","###########"], slots:2, cap:16},
    {name:"Two Signatures", hint:"Gate AB needs two signatures at once. Trace a separate route to each switch.", rows:["###########","#a..#######","###.#######","#..S..X..D#","###.#######","#b..#######","###########"], slots:2, cap:16},
    {name:"The Last Dispatch", hint:"Reach C past both seals. Record C as the final echo and take the lower dispatch tunnel.", rows:["############","###a####c###","###.####.###","#..S..X..###","###.##.#####","#b..##..C.D#","############"], slots:3, cap:22}
  ];
  const shift = {U:[0,-1], D:[0,1], L:[-1,0], R:[1,0], W:[0,0]};
  function origin(level){
    for(let y=0;y<level.rows.length;y++){
      const x=level.rows[y].indexOf("S");
      if(x>=0)return [x,y];
    }
  }
  function switches(level,positions){
    return new Set(positions.map(([x,y])=>level.rows[y][x]).filter(c=>"abc".includes(c)));
  }
  function open(tile,on){
    if(tile==="X")return on.has("a")&&on.has("b");
    if("ABC".includes(tile))return on.has(tile.toLowerCase());
    return tile!=="#";
  }
  function simulate(level,tapes,live){
    const scripts=[...tapes,live];
    let pos=scripts.map(()=>origin(level));
    let blocked=false;
    for(let t=0;t<live.length;t++){
      const on=switches(level,pos);
      pos=pos.map(([x,y],i)=>{
        const [dx,dy]=shift[scripts[i][t]||"W"];
        const tile=level.rows[y+dy]?.[x+dx]??"#";
        if(open(tile,on)||(!dx&&!dy))return [x+dx,y+dy];
        if(i===scripts.length-1 && t===live.length-1)blocked=true;
        return [x,y];
      });
    }
    const [x,y]=pos.at(-1);
    return {pos,on:switches(level,pos),won:level.rows[y][x]==="D",blocked};
  }
  function fresh(chapter=0){return {chapter,tapes:[],live:""};}
  function valid(state){
    if(!state || !Number.isInteger(state.chapter)||!chapters[state.chapter])return false;
    const l=chapters[state.chapter], ok=s=>typeof s==="string"&&s.length<=l.cap&&/^[UDLRW]*$/.test(s);
    return Array.isArray(state.tapes)&&state.tapes.length<=l.slots&&state.tapes.every(s=>ok(s)&&s.length)&&ok(state.live);
  }
  function apply(s,action){
    const l=chapters[s.chapter], tapes=s.tapes.slice(), live=s.live;
    if(action==="undo"){
      if(live)return {...s,live:live.slice(0,-1)};
      if(tapes.length)return {...s,live:tapes.pop(),tapes};
    }
    if(simulate(l,tapes,live).won)return s;
    if(action==="record"&&live.length&&tapes.length<l.slots)return {...s,tapes:[...tapes,live],live:""};
    if(Object.hasOwn(shift,action)&&live.length<l.cap)return {...s,live:live+action};
    return s;
  }
  return {chapters,origin,switches,open,simulate,apply,valid,fresh};
})();
if(typeof module!=="undefined")module.exports=Courier;
