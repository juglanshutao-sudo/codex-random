// All coordinates and travels are millimetres on a 200 × 120 mm parent sheet.
const TIDE_EDITION = (() => {
  const drop = (x,y,r,ink) => ({kind:'drop',x,y,r,ink});
  const comb = (angle,pitch,offset,travel) => ({kind:'comb',angle,pitch,offset,travel});
  function shell(x,y,strata,dx,dy) {
    return strata.map(([r,ink],i)=>drop(x+dx*i,y+dy*i,r,ink));
  }
  const front = {
    title:'回浪', english:'The returning tide', base:0,
    palette:['#142f38','#225c66','#6a9389','#c7d0af','#eed8ae','#c65f3e'],
    names:['深靛','海松','灰绿','青瓷','贝白','赭红'],
    ops:[
      ...shell(31,104,[[49,1],[33,3],[36,0],[28,4],[34,2],[25,0],[26,1],[21,4],[20,1]],1.9,-1.7),
      ...shell(97,41,[[40,2],[30,0],[22,4],[28,1],[14,5],[23,0],[18,3],[17,1]],1.6,.9),
      ...shell(176,98,[[49,1],[36,4],[38,0],[32,2],[18,5],[31,0],[25,3],[26,1]],-1.8,-.8),
      ...shell(2,0,[[27,1],[19,4],[20,2],[14,0]],1.6,1),
      ...shell(185,-10,[[41,3],[34,1],[26,0],[18,2]],-2.2,1),
      comb(-15,61,8,25),comb(72,12,4,25),comb(74,12,10,-11),comb(-11,64,17,23)
    ]
  };
  const back = {
    title:'露沙', english:'Where the sand remains', base:0,
    palette:['#e5c89d','#c59d73','#f4dfb8','#647c77','#9e4836','#233d40'],
    names:['砂金','湿砂','贝白','灰潮','赤土','墨礁'],
    ops:[
      ...shell(-7,89,[[63,1],[44,2],[41,3],[38,0],[30,4],[34,2],[24,1],[24,0]],2.3,-1.8),
      ...shell(88,127,[[44,3],[39,2],[35,4],[31,0],[22,1],[21,2]],1.2,-1.7),
      ...shell(156,35,[[47,1],[34,2],[35,3],[31,0],[17,5],[26,2],[22,1],[18,4],[18,2]],2.2,1),
      ...shell(207,120,[[23,3],[17,2],[14,4],[13,0]],-2,-1),
      comb(18,52,10,20),comb(-64,18,-6,-20),comb(-63,18,3,9),comb(8,79,14,-24)
    ]
  };
  return {format:'tide-endpapers/1', sheets:[front,back]};
})();
if (typeof module !== 'undefined') module.exports = TIDE_EDITION;
