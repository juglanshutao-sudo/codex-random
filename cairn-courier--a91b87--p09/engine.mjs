export const places = {
  post: {name:'Alder Post', x:78, y:235, detail:'The westbound cart has left. Your mail goes east on foot.'},
  kiln: {name:'Limekiln', x:225, y:135, detail:'The kiln keeper watches the western path for the post.'},
  ford: {name:'Ash Ford', x:222, y:342, detail:'A low stone bridge carries the road over black water.'},
  hut: {name:'Crow Bothy', x:402, y:232, detail:'A turf-roofed shelter at the meeting of four paths.'},
  tower: {name:'Signal Tor', x:535, y:101, detail:'The signal keeper tends the lantern above the sea.'},
  mill: {name:'Rush Mill', x:536, y:329, detail:'The old water wheel marks the last inland settlement.'},
  pier: {name:'Skerry Pier', x:686, y:217, detail:'The east-coast packet takes the last bag of mail.'}
};
export const trails = [
 ['post','kiln','ridge'], ['post','ford','glen'], ['kiln','ford','glen'],
 ['kiln','hut','glen'], ['ford','hut','ridge'], ['hut','tower','ridge'],
 ['hut','mill','glen'], ['tower','mill','ridge'], ['tower','pier','glen'], ['mill','pier','ridge']
];
export const limit = 15;
export const capacity = 12;
const winds = ['Westerly','Easterly','Still','Squall'];

function hash(text) {
  let value = 2166136261;
  for (const ch of text) value = Math.imul(value ^ ch.charCodeAt(0), 16777619);
  return value >>> 0;
}
export function forecast(seed, turn) {
  let word = hash(seed+'|'+turn);
  word = Math.imul(word ^ word >>> 16, 0x85ebca6b);
  return winds[(word ^ word >>> 13) >>> 30];
}
export function begin(seed='MOSS-17') {
  if (typeof seed !== 'string' || !/^[A-Za-z0-9-]{1,24}$/.test(seed)) throw Error('Use 1–24 letters, digits or hyphens for the seed.');
  seed=seed.toUpperCase();
  const bits=hash(seed);
  const targets=[bits & 1 ? 'kiln':'ford',bits & 4 ? 'tower':'mill','pier'];
  return {seed,place:'post',turn:0,energy:capacity,rations:2,targets,receipts:[],status:'walking',history:[],log:[]};
}
export function load(state) {
  return state.targets.reduce((mass,id,index)=>mass+(state.receipts.includes(id)?0:[3,2,1][index]),0);
}
export function routes(state) {
  const wind=forecast(state.seed,state.turn);
  return trails.filter(([a,b])=>a===state.place || b===state.place).map(([a,b,type])=>{
    const to=a===state.place ? b:a;
    const delta=places[to].x-places[state.place].x;
    const east=delta>50,west=delta< -50;
    const against=(wind==='Easterly' && east)||(wind==='Westerly' && west);
    const withWind=(wind==='Westerly' && east)||(wind==='Easterly' && west);
    const weather=type==='glen'?0:wind==='Squall'?3:against?2:withWind?-1:0;
    const cost=(type==='ridge'?2:1)+Math.ceil(load(state)/3)+weather;
    return {to,type,cost,time:type==='ridge'?1:2};
  });
}
export function actions(state) {
  if(state.status!=='walking') return [];
  const choices=routes(state).map(r=>'walk:'+r.to);
  if(state.rations>0 && state.energy<capacity) choices.push('camp');
  if(state.targets.includes(state.place) && !state.receipts.includes(state.place)) choices.push('deliver');
  return choices;
}
export function act(state, action) {
  if (!actions(state).includes(action)) throw Error('That action is unavailable here.');
  const next={...state,receipts:[...state.receipts],history:[...state.history,action],log:[...state.log]};
  const weather=forecast(state.seed,state.turn);
  let note;
  if(action==='camp') {
    const gain=Math.min(6,capacity-state.energy);
    next.energy+=gain; next.rations--; next.turn++;
    note='Camped at '+places[state.place].name+' (+'+gain+' stamina).';
  } else if(action==='deliver') {
    next.turn++;
    next.receipts.push(state.place);
    note='Delivered to '+places[state.place].name+'.';
  } else {
    const route=routes(state).find(r=>action==='walk:'+r.to);
    next.turn+=route.time; next.energy-=route.cost;
    if(next.energy<0) {
      next.energy=0; next.status='stranded';
      note='Turned back short of '+places[route.to].name+'.';
    } else {
      next.place=route.to;
      note='Walked to '+places[route.to].name+' (−'+route.cost+' stamina).';
    }
  }
  if(next.status==='walking' && next.turn>limit) next.status='late';
  if(next.status==='walking' && next.place==='pier' && next.receipts.length===3) next.status='won';
  if(next.status==='walking' && next.turn>=limit) next.status='late';
  next.log.push({watch:next.turn,weather,note});
  return next;
}
export function scoring(s) {
  const finished=s.status==='won';
  return {receipts:s.receipts.length*100,finish:finished?50:0,
          time:finished?Math.max(0,limit-s.turn)*5:0,stamina:finished?s.energy:0};
}
export function score(s) {
  return Object.values(scoring(s)).reduce((sum,points)=>sum+points,0);
}
export function record(s) {
  return {format:'cairn-courier-1',seed:s.seed,actions:[...s.history],result:s.status,score:score(s),journal:s.log};
}
export function restore(data) {
  if(!data || data.format!=='cairn-courier-1' || typeof data.seed!=='string' || !Array.isArray(data.actions) || data.actions.length>limit) throw Error('Unrecognized journey file.');
  return data.actions.reduce(act,begin(data.seed));
}
