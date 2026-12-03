/* Plan a third sight with a closed bound on absolute measurement error. */
const Plan = (() => {
  const resolution = 1e-10; // degrees; below the precision of the teaching display
  function compare(predictions,tolerance) {
    const bands=predictions.map(p=>[Math.max(-90,p-tolerance),Math.min(90,p+tolerance)]);
    if (bands.length!==2) return {bands,kind:'unavailable'};
    const lo=Math.max(bands[0][0],bands[1][0]), hi=Math.min(bands[0][1],bands[1][1]);
    const delta=Math.abs(predictions[0]-predictions[1]);
    if(lo-hi>2*resolution) return {bands,delta,kind:'separate',clearance:lo-hi};
    if(Math.abs(hi-lo)<=2*resolution) {
      const contact=(lo+hi)/2;
      return {bands,delta,kind:'touch',shared:[contact,contact],witness:contact};
    }
    return {bands,delta,kind:'overlap',shared:[lo,hi],witness:(lo+hi)/2};
  }
  return {compare};
})();
if (typeof module!=='undefined') module.exports=Plan;
