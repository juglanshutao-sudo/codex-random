/* Pocket Estuary rules v1. The only portable save state is the public seed and legal actions. */
(function (root) {
  'use strict';
  const DAYS = 8, CAPACITY = 6, CAPITAL = 60;
  const FISH = [
    {name: '沙丁鱼', en: 'Sardine', latin: 'Sardina pilchardus', base: 9, life: 2, art: 'sardine'},
    {name: '鲭鱼', en: 'Mackerel', latin: 'Scomber scombrus', base: 12, life: 3, art: 'mackerel'},
    {name: '鲽鱼', en: 'Plaice', latin: 'Pleuronectes platessa', base: 15, life: 2, art: 'plaice'}
  ];
  const freshTrader = () => ({cash: CAPITAL, stock: [], paid: 0, revenue: 0, spoil: 0, salvaged: 0});
  function check(ok, message) { if (!ok) throw new Error(message); }
  function validateSeed(seed) {
    check(typeof seed === 'string' && seed.length > 0 && seed.length <= 48 && seed.trim() === seed && !/[\p{C}\p{Zl}\p{Zp}]/u.test(seed) && /[\p{L}\p{N}\p{P}\p{S}]/u.test(seed), '种子须为 1 至 48 个可打印字符，首尾不能有空格。');
    return seed;
  }
  function draw(seed, day, channel, size) {
    const s = JSON.stringify([seed, day, channel]);
    let n = 2166136261;
    for (let i = 0; i < s.length; i++) n = Math.imul(n ^ s.charCodeAt(i), 16777619);
    n ^= n >>> 16; n = Math.imul(n, 0x85ebca6b); n ^= n >>> 13;
    return (n >>> 0) % size;
  }
  function landing(seed, day) {
    return {fish: draw(seed,day,'species',3), qty: 2 + draw(seed,day,'crates',2),
      demand: 1 + draw(seed,day,'orders',3), market: draw(seed,day,'price',9)-3,
      priority: draw(seed,day,'ties',2) ? 'player' : 'rival'};
  }
  function price(fish, age, market) { return Math.max(1, FISH[fish].base + market - 2*age); }
  function valuation(day, lot, trader) {
    const immediate = Math.min(lot.qty, Math.max(0, lot.demand - trader.stock.length));
    const fresh = price(lot.fish,0,lot.market);
    const carry = day === DAYS ? 1 : price(lot.fish,1,0);
    const worth = immediate*fresh + (lot.qty-immediate)*carry;
    return {immediate, fresh, carry, worth};
  }
  function rivalPlan(seed, day, lot, trader) {
    const free = CAPACITY - trader.stock.length;
    const {immediate,fresh,carry,worth} = valuation(day,lot,trader);
    const margin = 56 + draw(seed,day,'rival-margin',24);
    const bid = free < lot.qty ? 0 : Math.min(trader.cash, Math.floor(worth*margin/100));
    return {bid, worth, margin, immediate, fresh, carry, free, budget:trader.cash};
  }
  function open(s) {
    s.phase = 'bid'; s.lot = landing(s.seed,s.day);
    s.plan = rivalPlan(s.seed,s.day,s.lot,s.rival);
  }
  function create(seed) {
    const s = {seed:validateSeed(seed), day:1, player:freshTrader(), rival:freshTrader(), logs:[], actions:[]};
    open(s); return s;
  }
  function maxBid(s) { return s.player.stock.length+s.lot.qty <= CAPACITY ? s.player.cash : 0; }
  function seal(s,bid) {
    check(s.phase === 'bid', '这批鱼货已经开封。');
    check(Number.isSafeInteger(bid) && bid >= 0 && bid <= maxBid(s), '报价须为可支付且装得下整批货的非负整数。');
    const {plan,lot} = s;
    let winner = null;
    if (bid+plan.bid > 0) winner = bid === plan.bid ? lot.priority : bid > plan.bid ? 'player' : 'rival';
    const before = {player:structuredClone(s.player), rival:structuredClone(s.rival)};
    if (winner) {
      const t = s[winner], amount = winner === 'player' ? bid : plan.bid;
      t.cash -= amount; t.paid += amount;
      for (let i=0; i<lot.qty; i++) t.stock.push({fish:lot.fish, landed:s.day});
    }
    s.pending = {day:s.day, lot:{...lot}, bid, plan:{...plan}, winner, before};
    s.phase='sell'; s.actions.push({bid});
  }
  function closeTrader(t, day, lot, sell) {
    const sales = t.stock.splice(0,sell);
    const receipts = sales.reduce((sum,c) => sum + price(c.fish,day-c.landed,lot.market),0);
    const aged = t.stock.filter(c => day-c.landed+1 >= FISH[c.fish].life);
    t.stock = t.stock.filter(c => day-c.landed+1 < FISH[c.fish].life);
    // At the final closing bell, non-expired stock clears for one coin per crate.
    const salvage = day === DAYS ? t.stock.splice(0) : [];
    t.cash += receipts + salvage.length;
    t.revenue += receipts + salvage.length;
    t.spoil += aged.length; t.salvaged += salvage.length;
    return {sales, receipts, aged, salvage, after:structuredClone(t)};
  }
  function close(s,sell) {
    check(s.phase === 'sell','请先封存报价。');
    check(Number.isSafeInteger(sell) && sell >= 0 && sell <= Math.min(s.player.stock.length,s.lot.demand),'出货数超出库存或今日买单。');
    const rivalSell = Math.min(s.rival.stock.length,s.lot.demand);
    const p = closeTrader(s.player,s.day,s.lot,sell);
    const r = closeTrader(s.rival,s.day,s.lot,rivalSell);
    s.logs.push({...s.pending,player:p,rival:r});
    s.actions.at(-1).sell = sell; delete s.pending;
    if (s.day === DAYS) { s.phase='over'; return; }
    s.day++; open(s);
  }
  function pack(s) { return {game:'pocket-estuary',version:1,seed:s.seed,actions:s.actions.map(a=>({...a}))}; }
  function restore(data) {
    check(data && data.game==='pocket-estuary' && data.version===1 && Array.isArray(data.actions) && data.actions.length<=DAYS,'不兼容的航次记录。');
    const s=create(data.seed);
    data.actions.forEach((a,index) => {
      check(a && typeof a==='object' && Object.keys(a).every(k=>k==='bid'||k==='sell'),'记录中有未知的指令。');
      seal(s,a.bid);
      if (Object.hasOwn(a,'sell')) close(s,a.sell);
      else check(index===data.actions.length-1,'未收市的交易只能位于记录末尾。');
    });
    return s;
  }
  const api={DAYS,CAPACITY,CAPITAL,FISH,create,seal,close,landing,price,maxBid,pack,restore,rivalPlan,valuation};
  if (typeof module==='object' && module.exports) module.exports=api;
  else root.Estuary=api;
})(globalThis);
