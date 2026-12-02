export const levels=[
  {id:'switchback',name:'Switchback Strait',region:'Inner harbor',blurb:'Turn the three-crossing bend and clear the opposing pair.',start:[1,2,1,3,-3],target:[2,1,2],budget:4,max:5,par:2},
  {id:'ebb',name:'Ebb Channel',region:'Inner harbor',blurb:'Read the underpasses. Two negative turns can open a cancellation.',start:[-2,-1,-2,1],target:[-1,-2],budget:3,max:4,par:2},
  {id:'outer',name:'Outer Banks',region:'Outer harbor',blurb:'Find the independent crossings that keep an inverse pair apart.',start:[1,3,-1,2,-3],target:[3,2,-3],budget:3,max:5,par:2},
  {id:'narrows',name:'The Narrows',region:'Outer harbor',blurb:'Clear the crowded approach until only two crossings remain.',start:[3,1,2,1,-2,3,-1,-3],target:[3,2],budget:6,max:8,par:5},
  {id:'tidal',name:'Tidal Lock',region:'Deep water',blurb:'Insert a returning pair to open a route through this mixed-sign bend.',start:[1,2,-1],target:[-2,1,2],budget:4,max:5,par:3,insert:true},
  {id:'last',name:'Lantern Reach',region:'Deep water',blurb:'Two interlocking bends hide the route into the last berth.',start:[1,2,1,3,2,3,-1,-3],target:[2,3,1,2,-1,3],budget:7,max:8,par:6}
].map(l=>({strands:4,insert:false,...l}));
