/** Compact one-based stitch completion runs, inclusive at both ends. */
export function checkpoint(done,needle){
  const runs=[];
  for(const id of [...done].sort((a,b)=>a-b)){
    const last=runs.at(-1);
    if(last && id===last[1]+1)last[1]=id;
    else runs.push([id,id]);
  }
  return {needle,runs};
}
export function restore(progress,count){
  if(!progress || !Number.isInteger(progress.needle) || progress.needle<1 || progress.needle>count || !Array.isArray(progress.runs))throw Error('制作记录的针号或区间无效');
  let previous=0;const done=new Set();
  for(const run of progress.runs){
    if(!Array.isArray(run)||run.length!==2||!run.every(Number.isInteger)||run[0]<=previous||run[0]<1||run[1]<run[0]||run[1]>count)throw Error('制作记录含越界或重叠的针段');
    for(let id=run[0];id<=run[1];id++)done.add(id);
    previous=run[1];
  }
  return {needle:progress.needle,done};
}
function key(s,d){return [s.col,s.start,s.end,d.pattern.colors[s.color]].join('/')}
export function remap(done,source,target){
  const old=new Set([...done].map(id=>key(source.stitches[id-1],source)));
  return new Set(target.stitches.filter(s=>old.has(key(s,target))).map(s=>s.id));
}
export function nextOpen(done,needle,count){
  for(let step=1;step<=count;step++){
    const candidate=1+(needle-1+step)%count;
    if(!done.has(candidate))return candidate;
  }
  return null;
}
