/* Deterministic chart and accounting rules. Browser and Node share the same entry. */
const Brine = (() => {
  const goods = [
    {name:'粗海盐', short:'盐', weight:1}, {name:'灯塔油',short:'油',weight:2},
    {name:'靛染布',short:'布',weight:1}, {name:'窑陶',short:'陶',weight:2}
  ];
  const harbours = ['白堤','灯屿','靛湾','陶埠','鱼骨岬','燕尾洲','北锚湾','月牙浦'];
  const coords = [[0,0],[2,0],[2,2],[0,2]];
  const CAP=8, START=104, LIMIT=4096;
  function number(seed,...parts) {
    let h=(seed ^ 2166136261)>>>0;
    for (const n of parts) {
      h=Math.imul(h ^ (n+1),16777619)>>>0;
      h=Math.imul(h ^ h>>>15,2246822519)>>>0;
    }
    return (h ^ h>>>16)>>>0;
  }
  function invariant(ok,msg) { if(!ok) throw new Error(msg); }
  function index(n,max) {return Number.isInteger(n) && n>=0 && n<max;}
  function shuffle(items,seed,tag) {
    const a=items.slice();
    for(let i=a.length-1;i>0;i--) {
      const j=number(seed,tag,i)%(i+1);
      [a[i],a[j]]=[a[j],a[i]];
    }
    return a;
  }
  function price(w,port,day,g) {
    const home=w.ports[port].good===g;
    const base=[8,12,10,13][g];
    const variation=number(w.seed,20,port,day,g)%5;
    const ask=base+variation;
    const bid=home ? ask-3 : base+4+number(w.seed,21,port,g)%7+variation;
    return {ask:home?ask:null,bid};
  }
  function passage(w,from,to,day) {
    invariant(index(from,4)&&index(to,4)&&from!==to,'请选择另一座港口');
    const cross=coords[from][0]!==coords[to][0] && coords[from][1]!==coords[to][1];
    const base=cross?3:2;
    const adverse=(day+number(w.seed,33,from,to)%3)%3===0;
    const days=base+(adverse?1:0);
    return {days,fee:3*days+w.ports[to].fee,adverse};
  }
  function chart(seed) {
    invariant(Number.isInteger(seed)&&seed>=0&&seed<=0xffffffff,'航图号须为 0 至 4294967295 的整数');
    const names=shuffle(harbours,seed,1);
    const resources=shuffle([0,1,2,3],seed,2);
    const ports=names.slice(0,4).map((name,i)=>({name,good:resources[i],fee:1+number(seed,3,i)%4}));
    const w={seed,ports,orders:[],goal:0,limit:0};
    const [a,b,c]=shuffle([1,2,3],seed,4);
    const second=number(seed,5)%3===0?c:a;
    const pairs=[[0,a],[second,b],[c,number(seed,6)%2===0?0:a]];
    let day=1,loc=0,cash=START;
    for (const [i,[src,dst]] of pairs.entries()) {
      const g=ports[src].good;
      const max=Math.floor(CAP/goods[g].weight);
      const qty=Math.min(5,max-1)-number(seed,8,i)%2;
      const reward=qty*([8,12,10,13][g]+11)+11+number(seed,9,i)%10;
      const o={src,dst,g,qty,reward,due:0};
      if(i<2) {
        if(loc!==src) { const leg=passage(w,loc,src,day); day+=leg.days;cash-=leg.fee; }
        cash-=(qty+1)*price(w,src,day,g).ask;
        const leg=passage(w,src,dst,day); day+=leg.days;cash-=leg.fee;
        cash+=reward+price(w,dst,day,g).bid;
        o.due=day+1+number(seed,10,i)%3;
        loc=dst;
      }
      w.orders.push(o);
    }
    w.limit=day+5+number(seed,11)%3;
    w.orders[2].due=w.limit-1;
    w.goal=cash-4-number(seed,12)%5;
    return w;
  }
  function start(w) {return {seed:w.seed,port:0,day:1,cash:START,hold:[0,0,0,0],done:[],result:null,actions:[]};}
  function used(s) {return s.hold.reduce((sum,n,g)=>sum+n*goods[g].weight,0);}
  function legalAmount(n) {invariant(Number.isInteger(n)&&n>0&&n<=CAP,'货量须为正整数且在舱容以内');}
  function qualified(w,s) {return s.done.length>=2 && s.cash>=w.goal;}
  function move(w,s,action) {
    invariant(!s.result,'这艘船已结账');
    invariant(Array.isArray(action)&&s.actions.length<LIMIT,'无效或过长的行动记录');
    const [op,x,y]=action, expected={buy:2,sell:3,sail:2,deliver:2,wait:1,close:1};
    invariant(typeof op==='string'&&Object.hasOwn(expected,op)&&action.length===expected[op],'无法识别此行动');
    const n={...s,hold:s.hold.slice(),done:s.done.slice(),actions:s.actions.concat([action.slice()])};
    const g=w.ports[s.port].good;
    switch(op) {
      case 'buy': {
        legalAmount(x); const cost=price(w,s.port,s.day,g).ask*x;
        invariant(used(s)+goods[g].weight*x<=CAP,'舱位不足');
        invariant(s.cash>=cost,'现金不足');
        n.cash-=cost; n.hold[g]+=x;break;
      }
      case 'sell': {
        invariant(index(x,4),'货物无效');legalAmount(y);
        invariant(s.hold[x]>=y,'没有足够的现货');
        n.hold[x]-=y;n.cash+=price(w,s.port,s.day,x).bid*y;break;
      }
      case 'deliver': {
        invariant(index(x,3),'契约无效');
        const o=w.orders[x];
        invariant(!s.done.includes(x)&&s.port===o.dst&&s.day<=o.due&&s.hold[o.g]>=o.qty,'卸契需要按期抵港并备齐货物');
        n.cash+=o.reward;n.hold[o.g]-=o.qty;n.done.push(x);break;
      }
      case 'sail': {
        const leg=passage(w,s.port,x,s.day);
        invariant(s.day+leg.days<=w.limit,'抵港日将超出航季');
        invariant(s.cash>=leg.fee,'航费不足');
        n.port=x;n.day+=leg.days;n.cash-=leg.fee;break;
      }
      case 'wait':
        invariant(s.day<w.limit&&s.cash>=2,'无法继续泊港');
        n.day++;n.cash-=2;break;
      case 'close':
        n.result=qualified(w,s)?'won':'lost';break;
    }
    return n;
  }
  // One-leg comparison only. Each projection is replayed by the same port rules.
  function manifests(w,s,to) {
    if(s.result || s.port===to)return [];
    const leg=passage(w,s.port,to,s.day);
    if(s.day+leg.days>w.limit || s.cash<leg.fee)return [];
    const g=w.ports[s.port].good,ask=price(w,s.port,s.day,g).ask;
    const max=Math.min(Math.floor((CAP-used(s))/goods[g].weight),Math.floor((s.cash-leg.fee)/ask));
    const cases=[];
    for(let units=0;units<=max;units++){
      let trial={...s,actions:[]};
      const orders=[];
      function step(a){trial=move(w,trial,a);}
      if(units)step(['buy',units]);
      step(['sail',to]);
      const dockCash=trial.cash;
      w.orders.forEach((o,i)=>{
        if(o.dst===to && o.due>=trial.day && !trial.done.includes(i) && trial.hold[o.g]>=o.qty){
          step(['deliver',i]);orders.push(i);
        }
      });
      trial.hold.slice().forEach((n,g)=>{if(n)step(['sell',g,n]);});
      cases.push({units,orders,dockCash,arrival:trial.day,finalCash:trial.cash,actions:trial.actions});
    }
    return cases;
  }
  function witness(w) {
    const actions=[];let port=0;
    for(let i=0;i<2;i++) {
      const o=w.orders[i];
      if(port!==o.src) actions.push(['sail',o.src]);
      actions.push(['buy',o.qty+1],['sail',o.dst],['deliver',i],['sell',o.g,1]);
      port=o.dst;
    }
    actions.push(['close']);return actions;
  }
  function ticket(s) {return {format:'brine-1',seed:s.seed,actions:s.actions};}
  function replay(file) {
    invariant(file && file.format==='brine-1' && Array.isArray(file.actions) && file.actions.length<=LIMIT,'航志文件格式无效');
    const w=chart(file.seed);
    return file.actions.reduce((s,a)=>move(w,s,a),start(w));
  }
  return {goods,CAP,START,LIMIT,number,chart,price,passage,start,used,qualified,move,manifests,witness,ticket,replay};
})();
if(typeof module!=='undefined' && module.exports) module.exports=Brine;
