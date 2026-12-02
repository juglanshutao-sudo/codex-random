export const months = ['霜降','立冬','小雪','冬至','大寒','立春'];
const briefs = [
  ['潮汛赶集','桅杆挤满泊位。盐商请你趁河面尚未结冰，给往返的驳船留条活路。',1,-1,0],
  ['雾锁外港','两盏引航灯在雾里昼夜燃烧。卖鱼人把盐桶抱上堤，请议会开仓。',-1,0,0],
  ['北风压岸','屋檐结出一指长的冰。灶户送来一只空量斗，放在议长席前。',0,1,1],
  ['新船入埠','上游的运盐帆船提前入埠。码头上有人提议，现在就把公仓填满。',1,-1,0],
  ['长夜集市','夜市的炉火亮到天明。巡港人说，税船和灶船今夜都在等同一份法案。',0,0,0],
  ['风雪封堤','风雪掩住堤道。值守的脚夫捎来口信，最后几户人家还在等盐。',-1,1,1]
];
export const terms = [
  {key:'free',name:'不立约',short:'自由议决',desc:'下季保留选择。'},
  {key:'quay',name:'商会约',short:'下季薄税',desc:'下季按薄税征收。'},
  {key:'ward',name:'灶户约',short:'下季加配',desc:'下季实发达到需求＋1。'}
];
export const initialAction = () => ({tax:1,buy:1,ration:1,pledge:'free'});
export function start(seed=1703) {
  if (!Number.isSafeInteger(seed)||seed<0||seed>999999) throw Error('港历种子须为 0 至 999999 的整数。');
  return {seed,turn:0,cash:10,salt:5,quay:6,ward:6,hunger:0,pledge:'free',ending:null,log:[]};
}
export function weather(s) {
  let h=(s.seed+137)>>>0;
  for(let i=0;i<=s.turn;i++) h=(Math.imul(h,1664525)+1013904223)>>>0;
  const [title,story,ships,price,demand]=briefs[(h>>>14)%briefs.length];
  return {title,story,ships:3+ships,price:3+price,need:(s.turn<2?2:3)+demand};
}
export const endingText={
  hunger:['断炊的街巷','未领到的盐累计五袋。灶户推开议事厅的门，收回了公仓钥匙。'],
  quay:['空桅的港口','商会撤下最后一面旗。没有运盐人肯再替议会靠岸。'],
  ward:['落闩的议厅','灶户代表把议长铃放回桌上。港邦将重新选择它的议会。'],
  accord:['双印春约','春水漫过冻堤。两席代表一起在来年的预算簿上落印。'],
  vault:['仓廪迎春','公仓的盐袋一直堆到窗沿。下一届议会将带着这份储备开席。'],
  thaw:['薄冰初解','首艘春船鸣笛进港。议会守到了春天，账上仍有旧冬的欠缺。']
};
const cap = n => Math.max(0,Math.min(9,n));
export function settle(s,a) {
  return resolveBill(s,a,weather(s));
}
function resolveBill(s,a,w) {
  if (s.ending) throw Error('本届议会已闭会。');
  if(!a||!['tax','buy','ration'].every(k=>Number.isInteger(a[k])&&a[k]>=0&&a[k]<=2)
    ||!terms.some(t=>t.key===a.pledge)||s.turn===5&&a.pledge!=='free') throw Error('法案选项无效。');
  const income=w.ships*(a.tax+1), cost=w.price*a.buy, upkeep=4;
  const cash=s.cash+income-cost-upkeep;
  if(cash<0) throw Error('本季财源不足，减少收储或提高盐税。');
  const available=s.salt+2*a.buy;
  const served=Math.min(available,w.need+a.ration-1), short=Math.max(0,w.need-served);
  const salt=available-served;
  let quay=s.quay+1-a.tax, ward=s.ward+(short?-short:(served>w.need?1:0));
  let outcome='无到期承诺';
  if(s.pledge!=='free') {
    const met=s.pledge==='quay'?a.tax===0:served>w.need;
    const delta=met?2:-3;
    if(s.pledge==='quay') quay+=delta; else ward+=delta;
    outcome=(s.pledge==='quay'?'商会约':'灶户约')+(met?'兑现（＋2）':'失约（−3）');
  }
  // A signed promise brings one immediate vote, with an obligation next season.
  if(a.pledge==='quay') quay++;
  if(a.pledge==='ward') ward++;
  quay=cap(quay); ward=cap(ward);
  const hunger=s.hunger+short;
  const turn=s.turn+1;
  let ending=hunger>=5?'hunger':quay===0?'quay':ward===0?'ward':null;
  if(!ending&&turn===6) ending=quay>=7&&ward>=7?'accord':salt>=3&&cash>=5?'vault':'thaw';
  const action={tax:a.tax,buy:a.buy,ration:a.ration,pledge:a.pledge};
  const entry={month:months[s.turn],event:w.title,action,income,cost,upkeep,served,need:w.need,short,outcome,cash,salt,quay,ward,hunger};
  return {seed:s.seed,turn,cash,salt,quay,ward,hunger,pledge:a.pledge,ending,log:[...s.log,entry]};
}
export function record(s) {
  return {version:1,seed:s.seed,actions:s.log.map(x=>x.action),
    result:[s.turn,s.cash,s.salt,s.quay,s.ward,s.hunger,s.ending]};
}
export function replay(obj) {
  if(!obj||obj.version!==1||!Array.isArray(obj.actions)||obj.actions.length>6) throw Error('回放格式或版本无效。');
  if (!Object.hasOwn(obj,'seed') || !Number.isSafeInteger(obj.seed)) throw Error('回放须含整数港历种子。');
  let s=start(obj.seed);
  for(const a of obj.actions) s=settle(s,a);
  if(JSON.stringify(record(s).result)!==JSON.stringify(obj.result)) throw Error('回放结果与账册记录不一致。');
  return s;
}

// Public market scenarios, independent of the actual next seed draw.
// A plan must feed every household and keep the new promise without signing another.
export function pledgeOutlook(after) {
  if (after.ending || after.pledge === 'free') return [];
  const demand = after.turn < 2 ? 2 : 3;
  const markets = [
    {title:'顺航',ships:4,price:2,need:demand},
    {title:'常航',ships:3,price:3,need:demand},
    {title:'雾港',ships:2,price:3,need:demand},
    {title:'寒潮',ships:3,price:4,need:demand+1},
    {title:'封堤',ships:2,price:4,need:demand+1}
  ];
  return markets.map(market => {
    const ration = after.pledge === 'ward' ? 2 : 1;
    const required = market.need + ration - 1;
    const buy = Math.max(0,Math.ceil((required-after.salt)/2));
    let plan = null;
    const maxTax = after.pledge === 'quay' ? 0 : 2;
    for (let tax=0; buy<=2 && tax<=maxTax; tax++) {
      if (after.cash + market.ships*(tax+1) < 4 + buy*market.price) continue;
      const next = resolveBill(after,{tax,buy,ration,pledge:'free'},market);
      if (next.quay===0 || next.ward===0) continue;
      plan = {tax,buy,cash:next.cash,salt:next.salt};
      break;
    }
    return {market,plan};
  });
}
