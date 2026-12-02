export const TIMES = [
  { name: '清晨', time: '05:50', roman: 'I', en: 'FIRST LIGHT' },
  { name: '正午', time: '12:10', roman: 'II', en: 'HIGH SUN' },
  { name: '黄昏', time: '18:40', roman: 'III', en: 'AFTERGLOW' },
  { name: '深夜', time: '00:30', roman: 'IV', en: 'MIDNIGHT' },
];
// Each occupation has a fixed daily cycle. A resident's objects persist even when they leave.
export const LIVES = [
  ['修琴师', '琴', '1001', '她轻轻拉过新弦，等木头醒来。', '铺子开了，窗边只剩倒扣的谱架。', '最后一位客人还在楼下试琴。', '夜深了，她终于能听清那根泛音。'],
  ['面包师', '麦', '1010', '老周已经把第一盘小面包放凉。', '他下楼守店，烤盘靠在窗边。', '灯下留了一只面包，给晚归的人。', '他睡去了，酵种还在慢慢膨起。'],
  ['航线绘图员', '图', '0110', '海图摊开着，屋里还很安静。', '她用透明尺在图上连起两个岛。', '灯下的航线，刚好绕过一片礁石。', '压纸石留在那座还没画完的海港。'],
  ['夜班护士', '花', '1001', '她给窗台的薄荷浇水，然后拉上帘。', '屋里安静，窗外的船声替她报时。', '她带上盛汤的杯子出了门。', '这天轮休，她在窗前读完了信。'],
  ['洗印师', '相', '0011', '遮光布垂着，暗房里没有人。', '他在河岸拍照，等一朵云移开。', '红灯亮起，一张肖像正从水里出现。', '照片在细绳上晾干，他还守着最后一张。'],
  ['补网人', '网', '1110', '绳结散在桌上，旧网摊开如一张地图。', '她用梭子补起一排菱形的洞。', '她提起补好的网，对着灯再看一遍。', '木梭搁回抽屉，网挂在窗后。'],
  ['书籍装帧师', '书', '0111', '裁纸刀压着折过一半的书页。', '他把散页排好，在书脊上穿过麻线。', '灯照着最后一本尚未合上的书。', '新书压在木板底下，他还在写书签。'],
  ['渡船员', '帆', '1010', '搪瓷杯还冒着热气，他刚翻过潮汐表。', '渡船在河心。家里的桌边留着空椅。', '倒扣的船帽旁，多了一张旧船票。', '值早班的人已经睡熟了。'],
];
export function hash(value) {
  let h = 2166136261;
  for (const char of value) h = Math.imul(h ^ char.codePointAt(0), 16777619);
  return h >>> 0;
}
export function random(seed) {
  let x = hash(seed) || 1;
  return () => { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; return (x >>> 0) / 4294967296; };
}
export const integer = (r, lo, hi) => lo + Math.floor(r() * (hi - lo + 1));
export function street(seed) {
  const r = random(`${seed}/facades-v1`);
  const total = integer(r, 7, 9);
  const weights = Array.from({length:total}, () => integer(r, 104, 164));
  const unit = 1340 / weights.reduce((a,b)=>a+b, 0);
  const buildings = [], rooms = [];
  const styles = ['pediment', 'mansard', 'steps', 'flat', 'gable', 'cornice'];
  const signs = ['舟具行','海岸书店','海星旅社','钟表修理','银盐照相','北岸茶室','唱片铺','渡口邮局','鲜花店'];
  const start = integer(r,0,5), signStart = integer(r,0,8);
  let x = -45;
  for (let i=0;i<total;i++) {
    const w = weights[i] * unit;
    const floors = integer(r,2,4), floorH=integer(r,29,38);
    const roof = 344 - floors * floorH - 11;
    const cols = w < 149 ? 3 : 4;
    const b={x,w,roof,cols,floors,floorH,style:styles[(start+i+integer(r,0,1))%styles.length], ink:integer(r,0,4), sign:signs[(signStart+i)%signs.length], trim:integer(r,0,2), feature:integer(r,0,3), number: 8+i*2, rooms:[]};
    for(let row=0;row<floors;row++) for(let col=0;col<cols;col++) {
      const bay=(w-18)/cols;
      const room={id:`${i}-${row}-${col}`, building:i, number:b.number, floor:floors-row+1, unit:col+1, x:x+9+bay*(col+.5), y:roof+12+row*floorH, w:Math.min(23,bay*.62), h:floorH-11, life:integer(r,0,LIVES.length-1), curtain:integer(r,0,5), pot:r()<.3};
      rooms.push(room);b.rooms.push(room);
    }
    buildings.push(b);x+=w;
  }
  return {seed,number:String(hash(seed)%10000).padStart(4,'0'),buildings,rooms};
}
export function moment(room, time) {
  const [name,mark,schedule,...story]=LIVES[room.life];
  return {name,mark,lit:schedule[time]==='1',story:story[time]};
}
export const DEFAULT = { version:1, seed:'鹭湾街', time:2, frames:[0,2,3], room:'' };
export function validate(value) {
  if(!value || value.version!==1 || typeof value.seed!=='string' || !value.seed.trim() || Array.from(value.seed).length>40 || !Number.isInteger(value.time) || value.time<0 || value.time>3 || !Array.isArray(value.frames) || !value.frames.length || value.frames.length>4 || value.frames.some(t=>!Number.isInteger(t)||t<0||t>3) || new Set(value.frames).size!==value.frames.length) throw Error('版画设置不完整');
  const seed=value.seed.trim();
  const room=typeof value.room==='string'&&street(seed).rooms.some(r=>r.id===value.room)?value.room:'';
  return {version:1,seed,time:value.time,frames:[...value.frames].sort((a,b)=>a-b),room};
}
