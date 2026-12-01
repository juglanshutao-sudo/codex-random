export const VERSION = 'pendulum-letter/1';
export const DURATION = 72;
export const RATE = 144;
export const BEATS = 12;
export const LIMITS = {
  fx: [.25, 1.5, .001], fy: [.25, 1.5, .001],
  dx: [0, .04, .001], dy: [0, .04, .001],
  phase: [0, 360, 1], offset: [0, 180, 1], plates: [1, 3, 1],
};
export const PRESETS = [
  {version:VERSION, title:'潮汐回信', fx:.68, fy:1.022, dx:.009, dy:.013, phase:49, offset:16, plates:2, gate:[1,1,0,1,1,1,1,0,1,1,1,1]},
  {version:VERSION, title:'风过长廊', fx:.730, fy:.735, dx:.011, dy:.022, phase:78, offset:48, plates:2, gate:[1,1,1,1,0,0,1,1,1,0,1,1]},
  {version:VERSION, title:'折翼来信', fx:.510, fy:1.019, dx:.019, dy:.007, phase:83, offset:28, plates:3, gate:[1,1,1,0,1,1,0,1,1,0,1,1]}
];
export const INKS = ['#1a5874','#c54e30','#8a662e'];
export function normalizeTitle(value) {
  if (typeof value !== 'string') throw Error('信题需要文字');
  const title = value.replace(/[\t-\r\u0085\u2028\u2029]+/gu, ' ').trim();
  if (!title || title.length > 36 || /[\u0000-\u001f\u007f]/u.test(title)) {
    throw Error('信题需为 1 至 36 个字符，且不能含控制符');
  }
  return title;
}
export function readScore(data) {
  if (!data || data.version !== VERSION) throw Error('谱本版本无法识别');
  const clean = {version:VERSION, title:normalizeTitle(data.title)};
  for (const [key, [min,max,step]] of Object.entries(LIMITS)) {
    const v = data[key];
    if (!Number.isFinite(v) || v < min || v > max || Math.abs(v/step - Math.round(v/step)) > 1e-7) throw Error('摆参数无效：'+key);
    clean[key] = v;
  }
  if (!Array.isArray(data.gate) || data.gate.length !== BEATS || !data.gate.every(v=>v===0 || v===1)) throw Error('需要十二个有效笔段');
  clean.gate = [...data.gate];
  return clean;
}
export function point(s, t, plate) {
  const shift = plate*s.offset*Math.PI/180;
  const x = 328*Math.exp(-s.dx*t)*Math.sin(2*Math.PI*s.fx*t + .2 - shift*.28);
  const y = 185*Math.exp(-s.dy*t)*Math.sin(2*Math.PI*s.fy*t + s.phase*Math.PI/180 + shift);
  const angle = -.13;
  return [500+x*Math.cos(angle)-y*Math.sin(angle), 348+x*Math.sin(angle)+y*Math.cos(angle)];
}
export function intervals(gate) {
  const spans=[];
  gate.forEach((down,i)=>{
    if (!down) return;
    const end=(i+1)*DURATION/BEATS;
    if (i && gate[i-1]) spans[spans.length-1][1]=end;
    else spans.push([i*DURATION/BEATS,end]);
  });
  return spans;
}
export function compile(score) {
  const spans = intervals(score.gate);
  return Array.from({length:score.plates},(_,plate)=>spans.map(([start,end])=>{
    const n=Math.round((end-start)*RATE);
    const xy = new Float64Array((n+1)*2);
    for(let i=0;i<=n;i++) xy.set(point(score,start+i/RATE,plate),i*2);
    return {start,end,xy};
  }));
}
