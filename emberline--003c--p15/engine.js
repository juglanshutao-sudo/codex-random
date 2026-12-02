/* State contains only resolved turns. A pending barrier belongs to the interface. */
const Emberline = (() => {
  const levels = [
    {id:"alder", name:"Alder Basin", subtitle:"The foothills", turns:["NE","SE","NE","SE"], stock:2, goal:3,
     map:["....~~..",".*..~1..","...2....","........","*....3..","......~~"]},
    {id:"juniper", name:"Juniper Narrows", subtitle:"The watershed", turns:["SE","NE","SE","SW","NE"], stock:2, goal:2,
     map:["..~..~..","*..1....","...~....","..2.....","*..3....","..~~...."]},
    {id:"cinder", name:"Cinder Crown", subtitle:"The high country", turns:["NW","SW","NW","SW","SE","NW"], stock:3, goal:3,
     map:[".~....~.","....1..*",".....~..","....2...","...3...*","~~...~.."]}
  ];
  const deltas = {N:[0,-1],S:[0,1],W:[-1,0],E:[1,0]};
  const names = {"1":"Lookout","2":"Cabin","3":"Seed bank"};
  const coord = i => String.fromCharCode(65 + i%8) + (Math.floor(i/8)+1);
  const at = name => {
    if (typeof name !== "string" || !/^[A-H][1-6]$/.test(name)) throw Error("Unknown square");
    return name.charCodeAt(0)-65 + 8*(Number(name[1])-1);
  };
  function start(level) {
    const cells=level.map.join("").split("");
    if(cells.length!==48) throw Error("Invalid map");
    return {cells,turn:0,stock:level.stock};
  }
  const canPlace = (s,i) => Number.isInteger(i) && i>=0 && i<48 && s.stock>0 && s.cells[i]===".";
  function forecast(level,s,barrier=null) {
    if (barrier!==null && !canPlace(s,barrier)) throw Error("Illegal barrier");
    const next=new Set();
    const wind=level.turns[s.turn] || "";
    s.cells.forEach((cell,i)=>{
      if(cell!=="*") return;
      for(const direction of wind) {
        const [dx,dy]=deltas[direction];
        const x=i%8+dx,y=Math.floor(i/8)+dy,j=y*8+x;
        if(x>=0 && x<8 && y>=0 && y<6 && j!==barrier && ".123".includes(s.cells[j])) next.add(j);
      }
    });
    return [...next].sort((a,b)=>a-b);
  }
  function result(level,s) {
    const saved=s.cells.filter(c=>names[c]).length;
    const ended=s.turn===level.turns.length || !s.cells.includes("*") || saved<level.goal;
    const green=s.cells.filter(c=>c===".").length;
    return {saved,ended,won:ended && saved>=level.goal,score:100*saved+green+3*s.stock};
  }
  function step(level,s,barrier=null) {
    if(result(level,s).ended) throw Error("Patrol ended");
    const next=forecast(level,s,barrier);
    const cells=s.cells.map(c=>c==="*"?"x":c);
    if(barrier!==null) cells[barrier]="=";
    for (const i of next) cells[i]="*";
    return {cells,stock:s.stock-Number(barrier!==null),turn:s.turn+1};
  }
  function replay(level,moves) {
    if(!Array.isArray(moves) || moves.length>level.turns.length) throw Error("Invalid record");
    return moves.reduce((s,move)=>step(level,s,move===null?null:at(move)),start(level));
  }
  // Each entry is the first resolved turn in which the original site was lost.
  function debrief(level,moves) {
    let current=start(level);
    const sites=current.cells.flatMap((c,i)=>names[c]?[{name:names[c],coordinate:coord(i),lostOn:null,index:i}]:[]);
    for(const move of moves) {
      current=step(level,current,move===null?null:at(move));
      for(const site of sites) {
        if(site.lostOn===null && !names[current.cells[site.index]]) site.lostOn=current.turn;
      }
    }
    return {...result(level,current),turn:current.turn,stock:current.stock,
      forest:current.cells.filter(c=>c===".").length,sites};
  }
  return {levels,names,coord,at,start,canPlace,forecast,step,result,replay,debrief};
})();
if(typeof module!=="undefined") module.exports=Emberline;
