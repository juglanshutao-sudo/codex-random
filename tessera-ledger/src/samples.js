// Original ornamental panels commissioned for the digital tile board.
const Samples = (() => {
  const names = {luna:'月下青蛾', hawk:'夹竹桃叶影', polyphemus:'暮色双瞳'};
  const ns='http://www.w3.org/2000/svg';
  function branch(x,y,angle,scale,color) {
    return '<g transform="translate('+x+' '+y+') rotate('+angle+') scale('+scale+')" fill="'+color+'"><path d="M-2 4C4-28 8-49 18-80L21-82C12-50 8-24 2 5Z"/><path d="M6-22Q-11-28-12-48Q2-43 8-28M11-43Q29-43 35-60Q17-59 12-48M15-61Q2-69 4-85Q17-79 17-68M18-74Q28-89 29-100Q18-96 17-82"/></g>';
  }
  function source(id) {
    const p='sample-'+id;
    const colors=id==='luna'?['#304c3f','#6b8267','#d2b17a','#718767']:
      id==='hawk'?['#d9cba2','#8b9c76','#e6dcc0','#81916e']:['#a76851','#bf8266','#e2bb83','#805b47'];
    const vines=branch(87,325,-54,1.3,colors[3])+branch(439,311,41,1.62,colors[3])
      +branch(38,168,-12,.97,colors[1])+branch(472,171,24,1.02,colors[1]);
    const marks='<path d="M18 34V18h16m432 0h16v16M18 306v16h16m432 0h16v-16" fill="none" stroke="'+colors[2]+'" stroke-width="4"/>';
    return '<svg xmlns="'+ns+'" width="500" height="340" viewBox="0 0 500 340"><rect width="500" height="340" fill="'+colors[0]+'"/><rect x="8" y="8" width="484" height="324" fill="none" stroke="'+colors[2]+'" stroke-width="3"/>'+marks+
      '<circle cx="'+(id==='luna'?378:id==='hawk'?112:250)+'" cy="'+(id==='polyphemus'?145:85)+'" r="'+(id==='polyphemus'?108:48)+'" fill="'+colors[2]+'"/>'+vines+
      '<g transform="translate(34 27) scale(1.08)">'+Plates.draw(id,p)+'</g></svg>';
  }
  return {names,source};
})();
