/* Wind score format, deterministic control frames and stereo string synthesis. */
const Eave = (() => {
  const RATE = 24000, STEP = 120, DURATION = 16, TAIL = 3, CELLS = 97;
  const COLORS = ['#f0a778', '#9fc7ac', '#91b9d9', '#c5a6cc'];
  const NAMES = ['杉', '竹', '桐', '松'];
  const DEGREES = [0, 90, 180, 270], NOTES = [50, 57, 53, 60];
  const limit = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const wrap = v => (v % 360 + 360) % 360;
  const arc = (a,b) => wrap(b-a+180)-180;
  function example() {
    // Original phrase, in knots: silent pickup, first arc, lull, crosswind, cadence.
    const knots = [[0,0,350],[1,.18,358],[2.5,.72,18],[3.8,.48,48],[5,.85,88],
      [6.2,.29,115],[7.2,0,150],[8,.16,165],[9.4,.71,192],[10.7,.48,216],
      [11.7,.8,261],[13,.9,278],[14,.33,305],[15.4,.51,340],[16,.21,350]];
    let j=0; const wind=[];
    for(let i=0;i<CELLS;i++){
      const t=i*DURATION/(CELLS-1);
      while(j<knots.length-2 && t>knots[j+1][0])j++;
      const [start,a,d]=knots[j], [end,b,e]=knots[j+1];
      const u=(1-Math.cos(Math.PI*(t-start)/(end-start)))/2;
      wind.push([+(a+(b-a)*u).toFixed(4),+wrap(d+arc(d,e)*u).toFixed(2)]);
    }
    return {format:'eave-score/1',title:'穿堂风',seed:7319,wind,strings:NOTES.map((note,i)=>({angle:DEGREES[i],note}))};
  }
  function portable(score){
    const extended=score.solo!==undefined||score.turns?.some(Boolean);
    return {...score,format:extended?'eave-score/2':'eave-score/1'};
  }
  function validate(o){
    const number=(v,lo,hi)=>Number.isFinite(v)&&v>=lo&&v<=hi;
    if(!o || !['eave-score/1','eave-score/2'].includes(o.format))throw Error('需要 eave-score/1 或 eave-score/2 格式的风谱。');
    if(typeof o.title!=='string'||!o.title.trim()||o.title.length>48)throw Error('曲名应为 1–48 个字符。');
    if(!Number.isInteger(o.seed)||!number(o.seed,0,4294967295))throw Error('阵风种子应为 0 至 4294967295 的整数。');
    if(!Array.isArray(o.wind)||o.wind.length!==CELLS||!o.wind.every(p=>Array.isArray(p)&&p.length===2&&number(p[0],0,1)&&number(p[1],0,360)))
      throw Error('风谱应含 97 个有效的风力与角度采样。');
    if(!Array.isArray(o.strings)||o.strings.length!==4||!o.strings.every(s=>s&&number(s.angle,0,360)&&Number.isInteger(s.note)&&number(s.note,36,72)))
      throw Error('四组弦均需要 0–360° 的迎风角与 C2–C5 范围的音高。');
    if(o.solo!==undefined&&(!Number.isInteger(o.solo)||o.solo<0||o.solo>3))throw Error('独听弦序号须为 0–3。');
    if(o.turns!==undefined&&(!Array.isArray(o.turns)||o.turns.length!==CELLS-1||!o.turns.every(v=>Number.isInteger(v)&&Math.abs(v)<=1)))throw Error('转向补圈须含 96 个有效的区间。');
    return {...(o.solo!==undefined?{solo:o.solo}:{}),...(o.turns?{turns:[...o.turns]}:{}),format:o.format,title:o.title.trim(),seed:o.seed,wind:o.wind.map(p=>[...p]),strings:o.strings.map(s=>({angle:s.angle,note:s.note}))};
  }
  // Two fixed endpoints define a stroke independently of pointer event density.
  function stroke(score,start,end,longWay){
    const distance=end.i-start.i;
    score.wind[start.i][1]=start.deg;score.wind[end.i][1]=end.deg;
    let sweep=arc(start.deg,end.deg);
    if(longWay)sweep+=sweep>0?-360:360;
    const turns=score.turns||Array(CELLS-1).fill(0);
    const first=Math.min(start.i,end.i),last=Math.max(start.i,end.i);
    if(first>0)turns[first-1]=0;
    if(last<CELLS-1)turns[last]=0;
    for(let i=first+1;i<last;i++){
      score.wind[i][1]=+wrap(start.deg+sweep*(i-start.i)/distance).toFixed(3);
    }
    for(let i=first;i<last;i++){
      turns[i]=Math.round((sweep/distance-arc(score.wind[i][1],score.wind[i+1][1]))/360);
    }
    if(turns.some(Boolean))score.turns=turns;else delete score.turns;
  }
  function sample(wind,t,turns){
    if(t>DURATION)return [0,wind[CELLS-1][1]];
    const index=limit(t/DURATION*(CELLS-1),0,CELLS-1);
    const i=Math.floor(index), p=wind[i], q=wind[Math.min(CELLS-1,i+1)], f=index-i;
    return [p[0]+(q[0]-p[0])*f,wrap(p[1]+(arc(p[1],q[1])+360*(turns?.[i]||0))*f)];
  }
  function register(previous,speed){
    const edges=[.29,.51,.74];
    while(previous<4 && speed>edges[previous-1]+.035)previous++;
    while(previous>1 && speed<edges[previous-2]-.035)previous--;
    return previous;
  }
  const wave=Float64Array.from({length:16384},(_,i)=>Math.sin(i*Math.PI/8192));
  const osc=p=>wave[Math.floor(p)&16383];
  function renderer(raw){
    const score=validate(raw), n=(DURATION+TAIL)*RATE;
    const left=new Float32Array(n),right=new Float32Array(n),trace=[];
    let state=score.seed>>>0, gust=0, pos=0;
    const levels=new Float64Array(4), active=[1,1,1,1];
    const phase=new Float64Array(4), breath=new Float64Array(4);
    const weights=Array.from({length:4},()=>new Float64Array(4));
    const increments=score.strings.map(s=>440*2**((s.note-69)/12)*16384/RATE);
    const pans=[-.75,.72,.42,-.48].map(p=>[Math.sqrt((1-p)/2),Math.sqrt((1+p)/2)]);
    function step(frames=80){
      for(let block=0;block<frames&&pos<n;block++){
        const t=pos/RATE,[speed,dir]=sample(score.wind,t,score.turns);
        state=(Math.imul(state,1664525)+1013904223)>>>0;
        gust=.976*gust+.024*(state/2147483648-1);
        const gains=[], goals=[], targetMix=[];
        for(let k=0;k<4;k++){
          const projection=Math.max(0,Math.cos(arc(score.strings[k].angle,dir)*Math.PI/180));
          const local=limit(speed*projection*(1+gust*.22),0,1);
          const energy=(score.solo!==undefined&&score.solo!==k)||local<.075?0:((local-.075)/.925)**1.3;
          active[k]=register(active[k],local);
          const a=energy>levels[k]?.035:.012;
          goals[k]=levels[k]+(energy-levels[k])*a;
          gains[k]=(goals[k]-levels[k])/STEP;
          targetMix[k]=Array.from({length:4},(_,h)=>(Number(h+1===active[k])-weights[k][h])*.055/STEP);
        }
        if((pos/STEP)%10===0)trace.push({t,levels:[...levels],partials:[...active]});
        for(let j=0;j<STEP;j++,pos++){
          let l=0,r=0;
          for(let k=0;k<4;k++){
            levels[k]+=gains[k];
            phase[k]=(phase[k]+increments[k])%16384;
            breath[k]=(breath[k]+increments[k]*1.0011)%16384;
            let voice=.23*osc(phase[k])+.09*osc(breath[k]*2);
            for(let h=0;h<4;h++){
              weights[k][h]+=targetMix[k][h];
              voice+=weights[k][h]*(.59*osc(phase[k]*(h+2))+.09*osc(breath[k]*(h+3)));
            }
            const v=.35*levels[k]*voice;
            l+=v*pans[k][0]; r+=v*pans[k][1];
          }
          const fade=Math.min(1,(n-1-pos)/(RATE*.06));
          left[pos]=Math.tanh(l)*fade;right[pos]=Math.tanh(r)*fade;
        }
      }
      return pos>=n;
    }
    return {step,left,right,trace,rate:RATE};
  }
  function render(s){const r=renderer(s);while(!r.step(400)){}return r;}
  function wav(r){
    const n=r.left.length, bytes=new Uint8Array(44+n*4), v=new DataView(bytes.buffer);
    const str=(i,s)=>{for(const c of s)v.setUint8(i++,c.charCodeAt(0));};
    str(0,'RIFF');v.setUint32(4,36+n*4,true);str(8,'WAVEfmt ');v.setUint32(16,16,true);
    v.setUint16(20,1,true);v.setUint16(22,2,true);v.setUint32(24,RATE,true);v.setUint32(28,RATE*4,true);
    v.setUint16(32,4,true);v.setUint16(34,16,true);str(36,'data');v.setUint32(40,n*4,true);
    for(let i=0;i<n;i++){
      v.setInt16(44+i*4,Math.round(limit(r.left[i],-1,1)*32767),true);
      v.setInt16(46+i*4,Math.round(limit(r.right[i],-1,1)*32767),true);
    }
    return bytes;
  }
  const noteName=n=>['C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B'][n%12]+(Math.floor(n/12)-1);
  return {RATE,STEP,DURATION,TAIL,CELLS,COLORS,NAMES,limit,wrap,arc,stroke,example,portable,validate,sample,register,renderer,render,wav,noteName};
})();
if(typeof module!=='undefined')module.exports=Eave;
