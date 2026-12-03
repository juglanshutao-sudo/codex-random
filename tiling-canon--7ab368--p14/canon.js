/* Interlock, an original cyclic percussion score. MIT. */
(function (root) {
  'use strict';
  const colors = ['#c04428', '#34644c', '#926527', '#485c83', '#86567a', '#336b73'];
  const kits = [
    { name: '榉木接力', en: 'Beech Relay', n: 12, motif: [0,1,5], phases: [0,3,6,9], bpm: 124, loops: 4, offset: 0,
      note: '从第 0 格的低鼓听起，第 3 格木块接棒，第 6 格落下陶音，第 9 格响起沙锤。' },
    { name: '釉上落雨', en: 'Rain on Glaze', n: 12, motif: [0,2,4], phases: [0,1,6,7], bpm: 96, loops: 3, offset: 2,
      note: '跟随第 0、2、4 格的陶音。颤动的沙声在相邻奇数格回答，后半圈把乐句交给铜与边击。' },
    { name: '夜班铜声', en: 'Brass after Dark', n: 16, motif: [0,1,4,5], phases: [0,2,8,10], bpm: 148, loops: 4, offset: 4,
      note: '第 0、1 格是一对铜声，紧接第 2、3 格的鼓框。第 8 格后的低音与木声复述开场。' }
  ];
  const drums = ['低鼓','木块','陶音','沙锤','铜片','框击'];
  const symbols = ['●','■','◆','▲','✦','×'];
  const mod = (a,n) => ((a % n) + n) % n;
  const sorted = a => [...a].sort((x,y) => x-y);
  function points(a,n, label) {
    if (!Array.isArray(a) || !a.length || a.length > n || a.some(v => !Number.isInteger(v) || v < 0 || v >= n) || new Set(a).size !== a.length)
      throw Error(label+'须为 0 到 '+(n-1)+' 内互不重复的整数，至少一个。');
    return a.slice();
  }
  function range(v,min,max,label) {
    if (!Number.isInteger(v) || v < min || v > max) throw Error(label+'须为 '+min+' 至 '+max+' 的整数。');
    return v;
  }
  function project(s) {
    if (!s || s.format !== 'interlock/1') throw Error('文件格式应为 interlock/1。');
    const n = range(s.n,2,24,'周期');
    const motif = sorted(points(s.motif,n,'动机'));
    const phases = points(s.phases,n,'入场');
    if (typeof s.title !== 'string' || !s.title.trim() || s.title.length > 64 || /[\x00-\x1f]/.test(s.title)) throw Error('曲名应为 1–64 个可见字符。');
    if (!Array.isArray(s.muted) || s.muted.length !== phases.length || s.muted.some(x => typeof x !== 'boolean')) throw Error('静音表须逐声部填写。');
    return {format:s.format,title:s.title.trim(),n,motif,phases,bpm:range(s.bpm,48,220,'速度'),
      loops:range(s.loops,1,8,'圈数'),kit:range(s.kit,0,2,'音色组'),muted:[...s.muted]};
  }
  function preset(id) {
    const k = kits[id];
    return project({format:'interlock/1',title:k.name,n:k.n,motif:k.motif,phases:k.phases,
      bpm:k.bpm,loops:k.loops,kit:id,muted:k.phases.map(()=>false)});
  }
  function sourceMap(s) {
    const beats = Array.from({length:s.n},()=>[]);
    s.phases.forEach((b,voice)=>s.motif.forEach(a=>beats[(a+b)%s.n].push({voice,a,b})));
    return beats;
  }
  function orbitKey(phases,n) {
    const variants = phases.map(b=> sorted(phases.map(c=>mod(c-b,n))));
    variants.sort((a,b)=>{ for(let i=0;i<a.length;i++) if(a[i]!==b[i]) return a[i]-b[i];return 0; });
    return variants[0].join(',');
  }
  function solve(n, input) {
    range(n,2,24,'周期');
    const a = points(input,n,'动机'), solutions = [], groups = {};
    let branches = 0;
    const masks = Array.from({length:n},(_,b)=>a.reduce((m,i)=>m | (1<<((i+b)%n)),0));
    const period = Array.from({length:n},(_,i)=>i+1).find(p=>masks[p%n]===masks[0]);
    const full = (1<<n)-1;
    function visit(used,phases) {
      branches++;
      if(used===full) {
        const row = sorted(phases);
        solutions.push(row);
        const key = orbitKey(row,n);
        (groups[key] ||= []).push(row);
        return;
      }
      const hole = (~used & full) & -(~used & full);
      // The unique row covering this hole fixes the next search choice.
      for(let b=1;b<n;b++) if((masks[b]&hole) && !(masks[b]&used))
        visit(used | masks[b], [...phases,b]);
    }
    if(n%a.length===0) visit(masks[0],[0]);
    return {solutions,groups,period,branches};
  }
  // Keep each voice on its own phase if that phase belongs to the target.
  // This realizes the lower bound given by the size of the set difference.
  function repair(s,solutions,locked=-1) {
    if(!Number.isInteger(locked)||locked < -1||locked>=s.phases.length)throw Error('要固定的声部无效。');
    let best=null;
    const visited=new Set();
    for(const row of solutions){
      if(row.length!==s.phases.length)continue;
      for(let rotation=0;rotation<s.n;rotation++){
        const target=sorted(row.map(phase=>(phase+rotation)%s.n)),key=target.join(',');
        if(visited.has(key))continue;
        visited.add(key);
        const targetSet=new Set(target);
        if(locked!==-1&&!targetSet.has(s.phases[locked]))continue;
        const moved=s.phases.map((phase,voice)=>targetSet.has(phase)?-1:voice).filter(v=>v>=0);
        if(best && moved.length>=best.moved.length)continue;
        const open=target.filter(phase=>!s.phases.includes(phase));
        const phases=s.phases.slice();
        moved.forEach((voice,i)=>{phases[voice]=open[i];});
        best={phases,moved};
        if(!moved.length)return best;
      }
    }
    return best;
  }
  function instrument(s,v){ return (kits[s.kit].offset+v)%drums.length; }
  function events(s, sampleRate=24000) {
    const step = sampleRate*30/s.bpm, data = [];
    for(let lap=0;lap<s.loops;lap++) s.phases.forEach((b,v)=>s.motif.forEach((a,k)=>{
      const beat = (a+b)%s.n;
      const inst = instrument(s,v);
      const accent = k===0 ? 1 : 0.62 + 0.07*((k+lap+s.kit)%4);
      const phrase = 0.89 + 0.11*Math.cos(Math.PI*2*(lap+(v%3)/3)/s.loops);
      data.push({lap,beat,voice:v,a,inst,gain:accent*phrase,
        frame:Math.round((lap*s.n+beat)*step)});
    }));
    data.sort((x,y)=>x.frame-y.frame || x.voice-y.voice);
    return {data,frames:Math.round(s.loops*s.n*step),sampleRate};
  }
  function synth(s, rate=24000) {
    const ev = events(s,rate), left=new Float32Array(ev.frames), right=new Float32Array(ev.frames);
    const tails=[.28,.13,.36,.14,.31,.17];
    for(const e of ev.data) {
      if(s.muted[e.voice]) continue;
      const pan = s.phases.length===1 ? 0 : ((e.voice*0.61803398875)%1)*1.24-.55;
      const L=Math.cos((pan+1)*Math.PI/4)*e.gain*.58, R=Math.sin((pan+1)*Math.PI/4)*e.gain*.58;
      const length=Math.ceil(tails[e.inst]*rate), pi2=Math.PI*2;
      let seed=(e.frame+103*(e.voice+1)+17)>>>0, previous=0;
      for(let i=0;i<length;i++) {
        const t=i/rate;
        seed=(Math.imul(1664525,seed)+1013904223)>>>0;
        const noise=seed/2147483648-1, high=(noise-previous)/1.8;
        previous=noise;
        let x;
        switch(e.inst) {
          case 0: x=Math.sin(pi2*(48*t+2.5*(1-Math.exp(-37*t))))*Math.exp(-18*t)+.18*noise*Math.exp(-160*t);break;
          case 1: x=(.72*Math.sin(pi2*652*t)+.28*Math.sin(pi2*1197*t))*Math.exp(-46*t);break;
          case 2: x=(.63*Math.sin(pi2*384*t)+.26*Math.sin(pi2*972*t)+.11*Math.sin(pi2*1575*t))*Math.exp(-16*t);break;
          case 3: x=high*Math.exp(-35*t)*(.6+.4*Math.sin(74*t));break;
          case 4: x=(.48*Math.sin(pi2*816*t)+.32*Math.sin(pi2*1263*t)+.2*Math.sin(pi2*1842*t))*Math.exp(-20*t);break;
          default: x=(.6*Math.sin(pi2*224*t)*Math.exp(-30*t)+.48*high*Math.exp(-49*t));
        }
        const fade=Math.min(1,(i+1)/12,(length-i)/(rate*.009));
        const j=(e.frame+i)%ev.frames;
        left[j]+=x*L*fade;right[j]+=x*R*fade;
      }
    }
    let peak=0;
    for(let i=0;i<left.length;i++) peak=Math.max(peak,Math.abs(left[i]),Math.abs(right[i]));
    if(peak>.96) for(let i=0;i<left.length;i++){left[i]*=.96/peak;right[i]*=.96/peak;}
    return {left,right,rate};
  }
  function wav(audio) {
    const {left,right,rate}=audio, bytes=new ArrayBuffer(44+left.length*4), view=new DataView(bytes);
    const tag=(p,str)=>[...str].forEach((c,i)=>view.setUint8(p+i,c.charCodeAt(0)));
    tag(0,'RIFF');view.setUint32(4,bytes.byteLength-8,true);tag(8,'WAVE');tag(12,'fmt ');
    view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,2,true);view.setUint32(24,rate,true);
    view.setUint32(28,4*rate,true);view.setUint16(32,4,true);view.setUint16(34,16,true);tag(36,'data');
    view.setUint32(40,bytes.byteLength-44,true);
    for(let i=0;i<left.length;i++){view.setInt16(44+4*i,Math.round(left[i]*32767),true);view.setInt16(46+4*i,Math.round(right[i]*32767),true);}
    return new Uint8Array(bytes);
  }
  function escapeXml(x){return String(x).replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&apos;'}[c]));}
  function score(s) {
    const w=190+s.n*35,h=168+s.phases.length*42, beats=sourceMap(s);
    const rows=s.phases.map((b,v)=>{
      const inst=instrument(s,v), y=114+v*42;
      return '<text x="20" y="'+y+'">'+(v+1)+' · '+drums[inst]+'  +'+b+'</text>'+beats.map((xs,i)=>
        '<text x="'+(158+i*35)+'" y="'+y+'" fill="'+colors[inst]+'">'+(xs.some(x=>x.voice===v)?symbols[inst]:'·')+'</text>').join('');
    }).join('');
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'"><rect width="100%" height="100%" fill="#faf7ed"/><g font-family="sans-serif" font-size="15" fill="#252721"><text x="20" y="32" font-size="24">'+escapeXml(s.title)+'</text><text x="20" y="58">♩ = '+s.bpm+' · 每格八分音符 · '+s.loops+' 圈 · 动机 '+s.motif.join(' ')+'</text>'+
      beats.map((_,i)=>'<text x="'+(158+i*35)+'" y="86">'+i+'</text>').join('')+rows+
      '<text x="20" y="'+(h-24)+'">每行一个声部；图形为击点，点为休止。格 0 起，循环演奏。</text></g></svg>';
  }
  function certificate(s){
    const beats=sourceMap(s);
    return {format:'interlock-cover/1',title:s.title,n:s.n,motif:s.motif,phases:s.phases,
      exact:beats.every(x=>x.length===1),beats:beats.map((sources,beat)=>({beat,sources}))};
  }
  const api = {colors,kits,drums,symbols,mod,project,preset,sourceMap,orbitKey,solve,repair,instrument,events,synth,wav,score,certificate};
  if(typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Canon=api;
})(globalThis);
