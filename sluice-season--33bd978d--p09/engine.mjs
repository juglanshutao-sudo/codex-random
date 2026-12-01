export const routes = [
  {name:'柳埠', code:'甲', delay:1, role:'河埠', cap:5},
  {name:'石桥', code:'乙', delay:2, role:'桥市', cap:5},
  {name:'茶坳', code:'丙', delay:2, role:'茶园', cap:5},
  {name:'望坪', code:'丁', delay:3, role:'梯田', cap:5}
];
export const seasons = [
  {name:'谷雨初晴',type:'入门', water:3, cap:7, cistern:[1,1,1,1], spring:[2,2,2,2,2,1,0],
    needs:[[0,0,1,0],[3,0,0,0],[0,1,0,1],[0,0,0,0],[0,0,2,3],[2,2,0,0],[0,1,1,0]]},
  {name:'双溪争水',type:'进阶', water:4, cap:6, cistern:[2,0,1,0], spring:[1,3,1,3,1,3,3,0,0],
    needs:[[1,0,0,0],[0,0,1,0],[1,0,0,0],[0,2,0,3],[0,0,3,0],[3,0,0,0],[0,0,0,2],[0,3,0,0],[1,0,1,0]]},
  {name:'末伏断泉',type:'挑战', water:3, cap:5, cistern:[1,1,1,1], spring:[3,4,3,0,4,1,2,0,1,0],
    needs:[[1,0,0,0],[0,1,0,0],[0,0,1,1],[0,0,0,3],[0,3,0,0],[0,0,2,0],[3,0,0,0],[0,0,0,3],[0,2,0,0],[1,0,1,0]]}
];
const sum = a => a.reduce((x,y)=>x+y,0);
function dawn(s, level) {
  const i=s.day-1;
  const stock=[...s.stock], arrivals=[0,0,0,0];
  const queue=s.queue.filter(packet=>{
    if(packet.due!==s.day) return true;
    arrivals[packet.to]+=packet.amount;
    return false;
  });
  let spill=Math.max(0,s.water+level.spring[i]-level.cap);
  for(let g=0;g<4;g++){
    stock[g]+=arrivals[g];
    spill+=Math.max(0,stock[g]-routes[g].cap);
    stock[g]=Math.min(stock[g],routes[g].cap);
  }
  return {...s,queue,stock,arrivals,dawnSpill:spill,spill:s.spill+spill,
    input:s.input+level.spring[i],water:Math.min(level.cap,s.water+level.spring[i])};
}
export function start(level) {
  return dawn({day:1,water:level.water,stock:[...level.cistern],queue:[],used:0,spill:0,
    input:level.water+sum(level.cistern),outcome:'',missing:[]},level);
}
export function step(s,level,gate=-1,amount=0) {
  if(s.outcome) throw Error('水季已结束');
  if(!Number.isInteger(gate)||gate< -1||gate>3||!Number.isInteger(amount)||
    (gate===-1?amount!==0:amount<1||amount>3||amount>s.water)) throw Error('开闸量无效');
  const queue=[...s.queue];
  if(gate>=0) queue.push({to:gate,amount,due:s.day+routes[gate].delay});
  const used=s.stock.map((n,g)=>Math.min(level.needs[s.day-1][g],n));
  const missing=used.map((n,g)=>level.needs[s.day-1][g]-n);
  const next={...s,water:s.water-amount,stock:s.stock.map((n,g)=>n-used[g]),queue,
    used:s.used+sum(used),missing,outcome:sum(missing)?'loss':s.day===level.spring.length?'win':''};
  return next.outcome?next:dawn({...next,day:s.day+1},level);
}
export function audit(s) {
  return s.input-s.water-sum(s.stock)-sum(s.queue.map(p=>p.amount))-s.used-s.spill;
}

// Isolate one village so later shortages can be inspected even if another village would end the run.
export function outlook(s,level,g,amount=0) {
  let stock=s.stock[g];
  const proposalDay=s.day+routes[g].delay;
  const rows=[];
  for(let day=s.day;day<=level.needs.length;day++){
    const scheduled=s.queue.filter(p=>p.to===g&&p.due===day).reduce((total,p)=>total+p.amount,0);
    const arrivals=scheduled+(day===proposalDay?amount:0);
    const available=Math.min(routes[g].cap,stock+arrivals);
    const demand=level.needs[day-1][g];
    const lack=Math.max(0,demand-available);
    stock=Math.max(0,available-demand);
    rows.push({day,demand,available,lack,stock});
  }
  return rows;
}
