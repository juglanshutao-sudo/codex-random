export const cast = [
  {name:'Ada',role:'The critic',taste:[1,-1,0],dir:1,allies:[1,4]},
  {name:'Basil',role:'The poet',taste:[-1,1,0],dir:-1,allies:[2,3]},
  {name:'Cleo',role:'The maker',taste:[0,-1,1],dir:1,allies:[0,3]},
  {name:'Dario',role:'The patron',taste:[1,0,-1],dir:-1,allies:[0,4]},
  {name:'Etta',role:'The dancer',taste:[-1,0,1],dir:1,allies:[1,2]}
];
export const genres=['Drama','Verse','Dance'];
export const levels=[
  {name:'Opening Night',budget:1,seats:[0,1,2,3,4],genres:[0,1,2],goal:'NYY',
   shows:['The Borrowed Crown','A Letter in Rain','Silk & Sparrow']},
  {name:'Second Company',budget:2,seats:[2,4,3,1,0],genres:[2,0,1],goal:'YYN',
   shows:['The Glass Stair','Masks at Midnight','The Last Witness']},
  {name:'Curtain Call',budget:3,seats:[3,0,4,2,1],genres:[1,2,0],goal:'NYN',
   shows:['A City of Bells','The Turning Key','Ash Wednesday']}
];
export function start(level){
  if(!Number.isInteger(level)||!levels[level])throw Error('Choose a listed programme.');
  return {level,seats:[...levels[level].seats],memory:[0,0,0,0,0],left:levels[level].budget,log:[],moves:[]};
}
export function forecast(state,move=-1){
  if(state.log.length>=3)throw Error('This programme is complete.');
  if(!Number.isInteger(move)||move < -1 ||move>=5)throw Error('Choose a neighboring pair.');
  if(move>=0 && !state.left)throw Error('No exchanges remain.');
  const seats=[...state.seats],n=(move+1)%5;
  if(move>=0)[seats[move],seats[n]]=[seats[n],seats[move]];
  const act=state.log.length,theme=levels[state.level].genres[act];
  const votes=seats.map((id,i)=>{
    const juror=cast[id],peer=seats[(i+juror.dir+5)%5];
    const taste=juror.taste[theme],neighbour=juror.allies.includes(peer)?2:-1,memory=state.memory[id];
    const total=taste+neighbour+memory;
    return {id,peer,taste,neighbour,memory,total,yes:total>0};
  });
  const yes=votes.filter(v=>v.yes).length;
  return {act,seats,votes,yes,pass:yes>=3,move};
}
export function commit(state,move=-1){
  const ballot=forecast(state,move),memory=[...state.memory];
  for(const v of ballot.votes)memory[v.id]=v.yes?1:-1;
  return {...state,seats:ballot.seats,memory,left:state.left-(move>=0?1:0),
    moves:[...state.moves,move],log:[...state.log,ballot]};
}
export function encode(level,moves){
  return 'JC1.'+(level+1)+'.'+(moves.length?moves.map(m=>m+1).join(''):'-');
}
export function decode(code){
  const match=/^JC1\.([1-3])\.(-|[0-5]{1,3})$/.exec(code);
  if(!match)throw Error('Expected a replay such as JC1.1.000.');
  let state=start(Number(match[1])-1);
  if(match[2]!=='-')for(const digit of match[2])state=commit(state,Number(digit)-1);
  return state;
}

// Count legal continuations of one chosen next move, preserving the live state.
export function rehearse(state,move){
  const after=commit(state,move),goal=levels[state.level].goal;
  let wins=0,paths=0;
  function visit(s){
    if(s.log.length===goal.length){
      paths++;
      if(s.log.every((ballot,i)=>ballot.pass===(goal[i]==='Y')))wins++;
      return;
    }
    visit(commit(s,-1));
    if(s.left)for(let seat=0;seat<s.seats.length;seat++)visit(commit(s,seat));
  }
  visit(after);
  return {ballot:after.log.at(-1),tomorrow:after.log.length<goal.length?forecast(after):null,wins,paths,left:after.left};
}
