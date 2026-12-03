/* The read-only brake log is derived from the same fixed-tick samples as the scene. */
(function(host){
  function summarize(level,seq,trace){
    const end=trace.at(-1);
    const spill=trace.findIndex(sample=>sample.lost>1e-10);
    let exceed=-1;
    for(const sample of trace)if(sample.amp>level.limit)exceed=sample.tick;
    const settle=end.quiet?end.tick-end.quiet+1:-1;
    return {seq:seq.slice(),trace,events:{spill,exceed,settle},amp:end.amp,fill:end.fill};
  }
  if(typeof module!=='undefined')module.exports={summarize};
  host.summarizeTeaRun=summarize;
})(globalThis);
