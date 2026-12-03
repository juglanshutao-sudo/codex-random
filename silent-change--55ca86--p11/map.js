'use strict';
const points={P:[115,71],T:[325,71],L:[115,192],C:[325,192],R:[531,192]};
function scenic(group,face){
  const c=group?'#b7e4c7':'#f2af82',ink='#253c31';
  let art;
  if(group===0 && face===0)art='<path d="M-21 -11h42l5 9h-52z" fill="'+ink+'"/><path d="M-16 -10l-2 8m9-8l-1 8m9-8v8m10-8l1 8m8-8l2 8" stroke="'+c+'" stroke-width="3"/><path d="M-18 0v9m36-9v9M-19 9h38" fill="none" stroke="'+ink+'" stroke-width="2"/>';
  if(group===0 && face===1)art='<path d="M-23 11h47V5h-8v-6H8v-6H0v-6h-8v6h-6v7h-9z" fill="'+ink+'"/><path d="M-21 -5L0 -20l23 16" fill="none" stroke="'+ink+'" stroke-width="2"/>';
  if(group===1 && face===0)art='<path d="M-18 -15h36v28h-36zM-14 -11v19h28v-19z" fill-rule="evenodd" fill="'+ink+'"/><path d="M0 -12v23m-15-13h30" stroke="'+ink+'" stroke-width="2"/>';
  if(group===1 && face===1)art='<path d="M-18 12V-1a18 16 0 0136 0v13z" fill="'+ink+'"/><path d="M5 -11a8 8 0 10 6 12A8 8 0 015 -11z" fill="'+c+'"/><path d="M-20 12h40" stroke="'+ink+'" stroke-width="3"/>';
  const type=group?'●':'▲';
  return '<rect x="-51" y="-24" width="102" height="50" rx="3" fill="#0b211b" transform="translate(2 3)"/><rect x="-51" y="-25" width="102" height="48" rx="3" fill="'+c+'" stroke="#eff1dc"/><g transform="translate(-17 0) scale(.86)">'+art+'</g><path d="M7 -17v32" stroke="'+ink+'" opacity=".45"/><text class="crewMark" x="27" y="-2" font-size="11" fill="'+ink+'" text-anchor="middle">'+type+(group?'绒':'铜')+'</text><text class="faceName" x="27" y="13" font-weight="700" font-size="12" fill="'+ink+'" text-anchor="middle">'+Stage.faces[group][face]+'</text>';
}
function drawMap(p,state,beat){
  const loc=Stage.stations;
  const nodes=Object.entries(points).map(([key,[x,y]])=>{
    const group=state[0]===key?0:state[2]===key?1:-1;
    const blocked=p.actor[beat]===key;
    const plate=group>=0?scenic(group,state[group*2+1]):'<circle r="13" fill="#183c31" stroke="#aac3a9" stroke-width="1.5"/><circle r="3" fill="#d1d9ba"/>';
    return '<g transform="translate('+x+' '+y+')">'+(key==='T'?'<ellipse rx="63" ry="35" fill="none" stroke="#e4c48a" stroke-width="1.4" stroke-dasharray="5 3"/>':'')+plate+(blocked?'<path d="M-42 -27l84 53m-84 0l84-53" stroke="#ffbb8c" stroke-width="3"/>':'')+'<rect x="-30" y="30" width="60" height="21" rx="1" fill="#173c31"/><text class="stationName" y="45" text-anchor="middle" fill="#f0f1db" font-size="14">'+key+' '+loc[key]+'</text></g>';
  }).join('');
  const lines='M115 71H325V192H531 M115 71V192H325';
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 650 280" role="img" aria-label="轨道：左台连候场与台心，候场连转台，转台连台心，台心连右台。铜组在'+loc[state[0]]+'，绒组在'+loc[state[2]]+'。"><defs><pattern id="floor" width="17" height="17" patternUnits="userSpaceOnUse"><path d="M17 0H0V17" fill="none" stroke="#73917a" opacity=".16"/></pattern><pattern id="wall" width="6" height="8" patternUnits="userSpaceOnUse"><path d="M0 8L6 0" stroke="#7b9680" opacity=".45"/></pattern></defs><rect x="15" y="7" width="620" height="261" fill="url(#floor)"/><path d="M23 235V20h604v215" fill="none" stroke="#7c9982"/><path d="M31 232V28h588v204" fill="none" stroke="#56735e" stroke-dasharray="3 5"/><path d="M24 21h602v8H24zM24 30h8v204h-8zm594 0h8v204h-8z" fill="url(#wall)"/><path d="M27 248Q325 271 623 248M28 252Q325 276 622 252" fill="none" stroke="#b5bea0"/><path d="'+lines+'" fill="none" stroke="#769280" stroke-width="7"/><path d="'+lines+'" fill="none" stroke="#284e3e" stroke-width="3"/><g fill="none" stroke="#82a28a"><path d="M452 57h112m-112 7h112m-112 8h112m-112 8h112m-112 8h112"/><path d="M448 54v40m120-40v40"/></g><text x="508" y="111" text-anchor="middle" font-size="12" fill="#b3c8b4">布景架</text>'+nodes+'<text x="324" y="275" text-anchor="middle" fill="#ccd9c3" font-size="12" letter-spacing="3">观众席</text></svg>';
}
