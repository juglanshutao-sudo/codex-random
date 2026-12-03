/* Comparing cues never changes the caller's working score. */
(function(root){
  'use strict';
  const S=typeof module!=='undefined'&&module.exports?require('./engine'):root.Stage;
  function compare(plot,score,beat){
    const rehearsal=S.replay(plot,score);
    if(rehearsal.error) throw Error(rehearsal.error.message);
    if(!Number.isInteger(beat)||beat<1||beat>Math.min(score.length+1,plot.limit)) throw Error('请选择已排拍或下一拍。');
    const prefix=score.slice(0,beat-1);
    const before=beat===1?plot.start:rehearsal.history[beat-2].state;
    const options=[0,1].map(i=>S.actions(before,i).filter(action=>action!=='flip'||before[2*i]==='T'));
    const pairs=[];
    for(const copper of options[0]){
      for(const felt of options[1]){
        const cue=[copper,felt], tx=S.advance(plot,before,beat,cue);
        if(tx.code){
          pairs.push({cue,outcome:'conflict',reason:tx.message,code:tx.code});
          continue;
        }
        const solution=S.search(plot,tx.state,beat);
        pairs.push({
          cue,after:tx.state,outcome:solution.path?'on-time':'late',
          earliest:solution.path?beat+solution.path.length:null,
          ways:solution.count,continuation:solution.path
        });
      }
    }
    return {plot:plot.id,beat,deadline:plot.limit,prefix,before,recorded:score[beat-1]||null,options,pairs};
  }
  function inspect(plot,report,index){
    const pair=report.pairs[index];
    if(!pair)throw Error('请选择一对指令。');
    if(pair.outcome==='conflict') return {reason:pair.reason};
    if(pair.outcome==='on-time') return {
      reason:'最早第 '+pair.earliest+' 拍到位；能在该拍亮灯的续谱有 '+pair.ways+' 条。',
      readyScore:[...report.prefix,pair.cue,...pair.continuation]
    };
    const blocked=plot.actor[report.beat+1];
    if(blocked && [pair.after[0],pair.after[2]].includes(blocked)){
      return {reason:'下一拍演员整拍占'+S.stations[blocked]+'，车仍停在该站，下一拍任何指令都会冲突。'};
    }
    const latePlot={...plot,limit:plot.limit+8};
    const relaxed=S.search(latePlot,pair.after,report.beat);
    if(!relaxed.path) return {reason:'即使把亮灯延到第 '+latePlot.limit+' 拍，也找不到合法接续。'};
    const earliest=report.beat+relaxed.path.length;
    return {lateEarliest:earliest,reason:'本拍走得通。若只延后亮灯，最早第 '+earliest+' 拍到位，比原截止晚 '+(earliest-plot.limit)+' 拍。'};
  }
  const api={compare,inspect};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.CueStrategy=api;
})(globalThis);
