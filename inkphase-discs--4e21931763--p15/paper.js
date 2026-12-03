/* A stationary reading at each printed tick, with an explicit local registration model. */
(function(root) {
  const g = typeof module === 'object' ? require('./geometry') : root.Inkphase;
  const rings = {opening: 0, return: 5, offbeat: 4};
  function exercise(edition) {
    const ring = rings[edition.id];
    const [enter,leave] = edition.intervals[ring][0];
    const runs = [{direction:-1, center:enter}, {direction:1, center:g.wrap(-leave)}];
    return runs.flatMap(({direction,center}) =>
      [-2,-1,0,1,2].map(distance => ({ring,direction,phase:g.wrap(center+distance)})));
  }
  function fit(edition, observations) {
    const trials=exercise(edition);
    const shifts=[-2,-1,0,1,2].map(offset=>{
      let mismatches=0, count=0;
      trials.forEach(({ring,direction,phase},index)=>{
        const value=observations[index];
        if (value!=='B' && value!=='W') return;
        count++;
        const predicted=g.ink(edition,ring,-direction*phase+offset);
        if ((value==='B')!==predicted) mismatches++;
      });
      return {offset,mismatches,count};
    });
    return shifts;
  }
  const api={exercise,fit};
  if(typeof module==='object') module.exports=api;
  else root.PaperReading=api;
})(globalThis);
