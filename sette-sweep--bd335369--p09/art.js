"use strict";
// Original single-colour relief-style emblems for a harbour deck.
const Art=(()=>{
  const coin='<circle cx="40" cy="40" r="29"/><circle cx="40" cy="40" r="25" stroke-dasharray="2 3"/><circle cx="40" cy="40" r="21"/><path d="m40 21 3.8 12.4 11.8-5.8-7.6 10.9 12.8 3.6-13.2 2.2 6.4 11.6-10.9-7.1-5.4 12.1-1.1-13.2-12.4 4.7 8.7-10.1-11.9-5.6 13.2-.4z" fill="currentColor" stroke-width=".8"/><circle cx="40" cy="40" r="6.6" fill="#fbf3dc"/><circle cx="40" cy="40" r="3.6"/>';
  const cup='<path d="M24 22h32l-4 19q-2 8-12 13-10-5-12-13z"/><path d="M26 26h28M28 38h24M32 40q0 7 8 11 8-4 8-11M38 54v8l-9 4v3h22v-3l-9-4v-8M29 66h22M25 25q-14-7-12 4 1 9 15 14m27-18q14-7 12 4-1 9-15 14"/><path d="m40 27 5 5-5 5-5-5z" fill="currentColor"/><path d="M32 28v6m16-6v6M25 19h30"/>';
  const sword='<g transform="rotate(28 40 40)"><path d="M40 5l4 11-1 30h-6l-1-30z"/><path d="M40 12v33M29 46q11 5 22 0l3 3-2 4q-12-5-24 0l-2-4z"/><path d="M37 53h6v14h-6zM37 57l6-2m-6 7 6-2m-6 7 6-2"/><circle cx="40" cy="70" r="4"/></g><path d="m15 31 2-4 2 4-2 4zm42 23 2-4 2 4-2 4z" fill="currentColor"/>';
  const oar='<g transform="rotate(29 40 40)"><path d="m38 9 4 0 1 31q6 4 6 13l-3 16-6 5-6-5-3-16q0-9 6-13z"/><path d="M40 42v26m-5-18 2 15m8-15-2 15M36 38h8M37 12h6"/><path d="m36 7 1-2h6l1 2-1 3h-6z" fill="currentColor"/></g><path d="M14 37q4-5 8-1m35 16q4-4 8-1m-12 7q5-4 9-1"/>';
  const glyphs=[coin,cup,sword,oar];
  function emblem(i){return '<svg viewBox="0 0 80 80" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">'+glyphs[i]+'</svg>';}
  function card(id,kind,selected,disabled){const b=document.createElement('button');b.type='button';b.dataset.card=id;b.dataset.kind=kind;
    b.className='card s'+Scopa.suit(id)+(selected?' selected':'');b.disabled=disabled;b.setAttribute('aria-pressed',String(selected));b.setAttribute('aria-label',Scopa.name(id));
    b.innerHTML='<span class="rank">'+Scopa.rank(id)+'</span><span class="floret">✧</span>'+emblem(Scopa.suit(id))+'<span class="cardname">'+Scopa.suits[Scopa.suit(id)]+'</span><span class="tick" aria-hidden="true">✓</span>';return b;}
  return {card,emblem};
})();
