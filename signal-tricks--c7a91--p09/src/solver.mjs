export const SUITS = {F:'Flare', T:'Tide', R:'Reed'};
export function suit(card) { return card[0]; }
export function rank(card) { return Number(card.slice(1)); }
export function cardName(card) { return SUITS[suit(card)] + ' ' + rank(card); }
export function validateDeal(deal) {
  if (!deal || !Array.isArray(deal.leads) || !Array.isArray(deal.hand) ||
    deal.leads.length!==deal.hand.length || deal.hand.length<1 || deal.hand.length>7 ||
    ![...deal.leads,...deal.hand].every(c=>typeof c==='string' && /^[FTR][1-9]$/.test(c)) ||
    new Set([...deal.leads,...deal.hand]).size !== 2*deal.hand.length) throw Error('Invalid deal');
}
export function legalCards(lead, hand) {
  const follow = hand.filter(c=>suit(c)===suit(lead));
  return follow.length ? follow : hand;
}
export function outcome(lead, card) { return suit(lead)===suit(card) && rank(card)>rank(lead) ? 'W' : 'L'; }
export function replay(deal, route) {
  validateDeal(deal);
  if (!Array.isArray(route)||route.length>deal.hand.length) throw Error('Invalid route length');
  let hand = [...deal.hand], pattern='';
  for (const [i,card] of route.entries()) {
    if (!legalCards(deal.leads[i],hand).includes(card)) throw Error('Illegal card at trick '+(i+1));
    pattern+=outcome(deal.leads[i],card);
    hand=hand.filter(c=>c!==card);
  }
  return {pattern, hand};
}
export function solve(deal) {
  validateDeal(deal);
  const book=new Map();
  function visit(hand,route,pattern) {
    if (!hand.length) {
      if (book.has(pattern)) book.get(pattern).count++;
      else book.set(pattern,{route,count:1});
      return;
    }
    const lead=deal.leads[route.length];
    for (const card of legalCards(lead,hand)) {
      visit(hand.filter(c=>c!==card),[...route,card],pattern+outcome(lead,card));
    }
  }
  visit([...deal.hand],[],'');
  return book;
}
export function bits(mask) {
  let count=0; while(mask) {count+=mask&1;mask>>>=1;} return count;
}
export function compatible(book,target,mask) {
  return [...book.keys()].filter(p=>[...target].every((c,i)=>!(mask & (1<<i)) || c===p[i]));
}
export function analyze(book,target) {
  if (!book.has(target)) throw Error('Unreachable target');
  let minimum=Infinity, masks=[];
  for(let m=0;m<1<<target.length;m++) {
    const cost=bits(m);
    if(cost>minimum || compatible(book,target,m).length!==1) continue;
    if(cost<minimum) {minimum=cost;masks=[];}
    masks.push(m);
  }
  return {minimum,masks};
}
