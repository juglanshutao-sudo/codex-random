const DEMO = {
  version: 1, name: 'Night Transit', universes: 2,
  entries: [
    {kind:'fixture',id:'101',label:'Intimidator Spot 260 · 14 ch',location:'LX 1 · Stage left',size:14,universe:1,start:1,fixed:true},
    {kind:'fixture',id:'102',label:'Intimidator Spot 260 · 14 ch',location:'LX 1 · Stage right',size:14,universe:1,start:15,fixed:true},
    {kind:'fixture',id:'111',label:'SlimPAR 56 · 7 ch',location:'LX 2 · Stage left',size:7,universe:1,start:65,fixed:false},
    {kind:'fixture',id:'112',label:'SlimPAR 56 · 7 ch',location:'LX 2 · Stage right',size:7,universe:1,start:72,fixed:false},
    {kind:'fixture',id:'121',label:'Intimidator Spot 260 · 8 ch',location:'Boom · Stage left',size:8,universe:1,start:193,fixed:false},
    {kind:'fixture',id:'122',label:'Intimidator Spot 260 · 8 ch',location:'Boom · Stage right',size:8,universe:1,start:null,fixed:false},
    {kind:'reserve',id:'HOUSE',label:'House dimmer rack',location:'FOH · Existing patch',size:64,universe:1,start:97,fixed:true},
    {kind:'reserve',id:'GUEST',label:'Guest console hold',location:'Stage box B',size:48,universe:1,start:449,fixed:true},
    {kind:'fixture',id:'201',label:'SlimPAR 56 · 3 ch',location:'Deck · Stage left',size:3,universe:2,start:1,fixed:true},
    {kind:'fixture',id:'202',label:'SlimPAR 56 · 3 ch',location:'Deck · Stage right',size:3,universe:2,start:null,fixed:false}
  ]
};
if (typeof module !== 'undefined') module.exports = DEMO;
