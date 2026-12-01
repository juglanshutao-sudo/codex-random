/* Shared score, PCM and rehearsal-package engine. No runtime dependencies. */
(function (root) {
  'use strict';
  const rate = 22050;
  const titles = ['递出', '应答', '穿梭', '归还'];
  const timbres = { wood: '木块', palm: '掌根', rim: '杯沿', tap: '指扣' };
  const attacks = [0, 2, 3, 5, 7, 8, 10, 12, 14];
  const assignments = ['AAAAAAABB', 'AABBAAABB', 'ABABABABB', 'AABBBBBBB'];
  function initial() {
    return {
      version: 1, bpm: 113, voices: ['wood','rim'],
      bars: assignments.map(owners => Array.from({length:16}, (_, p) => {
        const i = attacks.indexOf(p);
        return i < 0 ? '-' : owners[i];
      }).join(''))
    };
  }
  function valid(s) {
    return s && s.version === 1 && Number.isInteger(s.bpm) && s.bpm >= 45 && s.bpm <= 200 &&
      Array.isArray(s.voices) && s.voices.length === 2 &&
      ['wood','palm'].includes(s.voices[0]) && ['rim','tap'].includes(s.voices[1]) &&
      Array.isArray(s.bars) && s.bars.length === 4 &&
      s.bars.every(b => typeof b === 'string' && /^[AB-]{16}$/.test(b) && /[AB]/.test(b) &&
        [...b].every((c,i) => (c === '-') === (s.bars[0][i] === '-')));
  }
  function clean(s) {
    if (!valid(s)) throw new Error('请使用含四段共同动机的有效双人谱文件。');
    return {version:1, bpm:s.bpm, voices:[...s.voices], bars:[...s.bars]};
  }
  function replace(s,i,c) { return s.slice(0,i) + c + s.slice(i+1); }
  function transfer(s,b,i) {
    const out = clean(s), c = out.bars[b][i];
    if (c === '-') return out;
    out.bars[b] = replace(out.bars[b], i, c === 'A' ? 'B' : 'A');
    return out;
  }
  function changeMotif(s,i) {
    const out = clean(s), remove = s.bars[0][i] !== '-';
    if (remove && s.bars[0].replaceAll('-','').length === 1) throw new Error('动机至少需要保留一个击点。');
    out.bars = s.bars.map((bar,b) => replace(bar, i, remove ? '-' : ((i+b)%2 ? 'B':'A')));
    return out;
  }
  function frame(bpm, step) { return Math.round(step*rate*60/(4*bpm)); }
  function events(s, bars) {
    clean(s);
    return bars.flatMap((b,j) => [...s.bars[b]].flatMap((c,i) =>
      c === '-' ? [] : [{owner:c, tick:16+j*16+i, frame:frame(s.bpm,16+j*16+i), bar:b, slot:i}]));
  }
  const soundCache = new Map();
  function sample(name) {
    if (soundCache.has(name)) return soundCache.get(name);
    const p = {
      wood:[285,720,.038,.085,.17], palm:[116,191,.046,.065,.47],
      rim:[970,1553,.040,.090,.03], tap:[508,946,.019,.050,.26],
      down:[1320,1642,.013,.043,.01], click:[900,1413,.013,.043,.01]
    }[name];
    const data = new Int16Array(Math.round(rate*p[3]));
    let seed = 37;
    for (let i=0;i<data.length;i++) {
      const t=i/rate;
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      const noise=(seed/2147483648-1)*Math.exp(-t/.008);
      const wave=.7*Math.sin(2*Math.PI*(p[0]*t + .12*(1-Math.exp(-t/.009)))) +
        .3*Math.sin(2*Math.PI*p[1]*t);
      const env=Math.min(1,t/.0014)*Math.exp(-t/p[2])*Math.min(1,(data.length-i)/32);
      data[i]=Math.round(20500*env*((1-p[4])*wave+p[4]*noise));
    }
    soundCache.set(name,data);
    return data;
  }
  function render(s,bars=[0,1,2,3], rehearsal=null) {
    const notes=events(s,bars), size=frame(s.bpm,16*(bars.length+1));
    const a=new Int16Array(size), b=new Int16Array(size);
    function strike(track,offset,name,gain=1,end=track.length) {
      const drum=sample(name);
      for(let i=0;i<drum.length && offset+i<end;i++)
        track[offset+i]=Math.max(-32768,Math.min(32767,track[offset+i]+Math.round(gain*drum[i])));
    }
    for(let i=0;i<4;i++) for(const track of [a,b])
      strike(track,frame(s.bpm,4*i),i?'click':'down',.52);
    for(const n of notes) {
      const first=n.owner==='A';
      let gain=n.slot%4===0?1:.82, end=size;
      if(rehearsal && n.owner===rehearsal.voice) {
        const pass=Math.floor(n.tick/16)-1;
        gain*=rehearsal.passes[pass].gain;
        end=frame(s.bpm,16*(pass+2));
      }
      if(gain)strike(first?a:b,n.frame,s.voices[first?0:1],gain,end);
    }
    return {a,b,notes};
  }
  const passNames=['听示范','轻声跟奏','接替演奏','合奏校对'];
  const passGains=[1,.25,0,1];
  function practicePlan(s,bar,voice) {
    clean(s);
    if(!Number.isInteger(bar)||bar<0||bar>3||!['A','B'].includes(voice))throw new Error('请选择乐段和练习声部。');
    const first=s.bars[bar].indexOf(voice);
    const passes=passNames.map((name,i)=>{
      const tick=16*(i+1);
      return {name,gain:passGains[i],frame:frame(s.bpm,tick),
        entry:first<0?null:frame(s.bpm,tick+first),slot:first};
    });
    return {bar,voice,passes};
  }
  function practice(s,bar,voice) {
    const plan=practicePlan(s,bar,voice), bars=Array(4).fill(bar);
    return {...render(s,bars,plan),plan};
  }
  function writeAscii(buf,offset,txt) { for(let i=0;i<txt.length;i++)buf.setUint8(offset+i,txt.charCodeAt(i)); }
  function wav(channels) {
    const n=channels.length, length=channels[0].length;
    const bytes=new Uint8Array(44+length*2*n), d=new DataView(bytes.buffer);
    writeAscii(d,0,'RIFF'); d.setUint32(4,bytes.length-8,true); writeAscii(d,8,'WAVEfmt ');
    d.setUint32(16,16,true); d.setUint16(20,1,true); d.setUint16(22,n,true);
    d.setUint32(24,rate,true); d.setUint32(28,rate*n*2,true);
    d.setUint16(32,n*2,true); d.setUint16(34,16,true); writeAscii(d,36,'data'); d.setUint32(40,length*2*n,true);
    for(let i=0,pos=44;i<length;i++) for(const ch of channels) { d.setInt16(pos,ch[i],true); pos+=2; }
    return bytes;
  }
  function stats(s) {
    const notes=events(s,[0,1,2,3]), count=s.bars[0].replaceAll('-','').length;
    const unique=new Set(notes.map(n=>n.tick));
    return {a:notes.filter(n=>n.owner==='A').length,b:notes.filter(n=>n.owner==='B').length,
      count:count*4, overlap:notes.length-unique.size, missing:count*4-unique.size};
  }
  function paper(s,voice) {
    clean(s);
    const first=voice==='A', symbol=first?'●':'◇', name=first?'甲':'乙';
    const bars=s.bars.map((bar,b)=>{
      const n=[...bar].filter(c=>c===voice).length;
      const groups=Array.from({length:4},(_,beat)=>'<div><small>'+ (beat+1) +' e &amp; a</small><strong>'+[...bar.slice(beat*4,beat*4+4)].map(c=>c===voice?symbol:'·').join(' ')+'</strong></div>').join('');
      return '<section><h2>'+String(b+1).padStart(2,'0')+'　'+titles[b]+'</h2><span>'+(n?n+' 击':'休止整小节，继续数四拍')+'</span><aside>'+groups+'</aside></section>';
    }).join('');
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>把一拍借给我 · '+name+'谱</title><style>@page{size:A4 portrait;margin:15mm}*{box-sizing:border-box}body{max-width:820px;margin:22px auto;padding:0 12px;color:#201f22;font:16px system-ui,sans-serif}header{border-top:8px solid;padding:12px 0}h1{font-size:40px;margin:8px 0}section{border-top:1px solid;padding:10px 0;break-inside:avoid}h2{display:inline;font-size:20px}section span{margin-left:12px}aside{display:grid;grid-template-columns:repeat(4,1fr);margin:12px 0;gap:4px}aside div{border-left:1px solid;padding-left:8px}small,strong{display:block}strong{font-size:23px}p{line-height:1.55}button{padding:10px}@media print{button{display:none}body{margin:0}}@media(max-width:480px){aside{grid-template-columns:repeat(2,1fr)}}@media print{aside{grid-template-columns:repeat(4,1fr)}}</style><header>H O C K E T　/　双人击奏谱<h1>把一拍借给我</h1>'+name+' 声部　'+timbres[s.voices[first?0:1]]+'　/　'+s.bpm+' BPM　/　4/4</header><p>先一起数四下准备拍。每格一个十六分音符，每组用「1 e &amp; a」数四格。遇 '+symbol+' 敲击，遇 · 休止。四段连续各奏一遍。两张谱的同列在同一时间。</p>'+bars+'<p>最后一拍之后一同收住。　BORROW A BEAT</p><button onclick="window.print()">打印此谱 / 保存 PDF</button></html>';
  }
  const encode=s=>new TextEncoder().encode(s);
  function zip(entries) {
    const parts=[], central=[];
    let offset=0,centralSize=0;
    for(const [name,data] of entries) {
      const key=encode(name), body=typeof data==='string'?encode(data):data;
      let crc=-1;
      for(const byte of body) {
        crc^=byte;
        for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);
      }
      crc=(~crc)>>>0;
      const local=new Uint8Array(30+key.length), ld=new DataView(local.buffer);
      ld.setUint32(0,0x04034b50,true); ld.setUint16(4,20,true); ld.setUint16(12,0x21,true);
      ld.setUint32(14,crc,true); ld.setUint32(18,body.length,true); ld.setUint32(22,body.length,true);
      ld.setUint16(26,key.length,true); local.set(key,30);
      const cent=new Uint8Array(46+key.length), cd=new DataView(cent.buffer);
      cd.setUint32(0,0x02014b50,true); cd.setUint16(4,20,true); cd.setUint16(6,20,true); cd.setUint16(14,0x21,true);
      cd.setUint32(16,crc,true); cd.setUint32(20,body.length,true); cd.setUint32(24,body.length,true);
      cd.setUint16(28,key.length,true); cd.setUint32(42,offset,true); cent.set(key,46);
      parts.push(local,body); central.push(cent); centralSize+=cent.length; offset+=local.length+body.length;
    }
    const end=new Uint8Array(22), ed=new DataView(end.buffer);
    ed.setUint32(0,0x06054b50,true); ed.setUint16(8,entries.length,true); ed.setUint16(10,entries.length,true);
    ed.setUint32(12,centralSize,true); ed.setUint32(16,offset,true);
    const out=new Uint8Array(offset+centralSize+22);
    let pos=0;
    for(const part of [...parts,...central,end]){out.set(part,pos);pos+=part.length;}
    return out;
  }
  function pack(s) {
    const {a,b,notes}=render(s);
    return zip([['duet.wav',wav([a,b])],['part-A.wav',wav([a])],['part-B.wav',wav([b])],
      ['score-A.html',paper(s,'A')],['score-B.html',paper(s,'B')],['composition.json',JSON.stringify(clean(s),null,2)],
      ['cue-sheet.csv','bar,slot,owner,sample\n'+notes.map(n=>[n.bar+1,n.slot+1,n.owner,n.frame].join(',')).join('\n')+'\n']]);
  }
  function practicePack(s,bar,voice) {
    const {a,b,notes,plan}=practice(s,bar,voice);
    const rows=['phase,bar,slot,voice,sample,guide_gain'];
    for(let i=0;i<4;i++)rows.push(['count-in',0,i*4+1,'both',frame(s.bpm,i*4),.52].join(','));
    for(const n of notes) {
      const pass=Math.floor(n.tick/16)-1;
      rows.push([pass+1,bar+1,n.slot+1,n.owner,n.frame,n.owner===voice?plan.passes[pass].gain:1].join(','));
    }
    const who=voice==='A'?'甲':'乙', first=plan.passes[0].slot;
    const info=['把一拍借给我 · 四轮接替',titles[bar]+' / '+s.bpm+' BPM / '+who+'练习',
      '四拍预备后，同一段连续演四遍。第一轮听，第二轮随轻声示范敲，第三轮由你接替，第四轮与原声校对。',
      '左声道为甲，右声道为乙。搭档始终按谱演奏。进度表样本从 WAV 文件头的第一个音频样本算起。',
      first<0?'本段该声部全休止。':who+'每轮的第一击在第 '+(first+1)+' 格。',
      ...plan.passes.map((p,i)=>(i+1)+' '+p.name+' / 起点样本 '+p.frame+' / 你的第一击样本 '+(p.entry??'休止'))];
    return zip([['relay.wav',wav([a,b])],['relay-cues.csv',rows.join('\n')+'\n'],['readme.txt',info.join('\n')+'\n']]);
  }
  const api={initial,valid,clean,transfer,changeMotif,frame,events,render,practicePlan,practice,practicePack,wav,stats,paper,pack,rate,titles,timbres};
  if(typeof module!=='undefined' && module.exports) module.exports=api;
  root.Beat=api;
})(globalThis);
