/* The score is measured in stereo sample frames from the first hook contact. */
(function (root) {
  "use strict";
  const rate = 24000, tau = Math.PI * 2;
  const defaults = {number:"407", trunks:"1100", terminal:"answer", seed:1898};
  const names = {
    lift:"摘机", dial:"拨号音", wind:"拨盘上弦", pulse:"断路脉冲", make:"复闭",
    rise:"群选举升", hunt:"试验干线", seize:"占用干线", level:"末级举升",
    rotate:"末级横移", busy:"忙音", ring:"回铃", answer:"接通", voice:"听筒余音",
    drop:"释放磁铁", home:"选择臂归位", hook:"挂机"
  };
  function compile(config) {
    const c = {...config};
    if (!/^\d{3}$/.test(c.number) || !/^[01]{4}$/.test(c.trunks) ||
        !["answer","ring","busy"].includes(c.terminal) || !Number.isInteger(c.seed) ||
        c.seed < 0 || c.seed > 999999)
      throw new Error("请输入三位号码、四个干线状态及 0–999999 的整数种子。");
    const events = [];
    let time = 0, trunk = 0;
    const frame = t => Math.round(t * rate);
    function add(kind, lane, offset, length, meta = {}) {
      events.push({frame:frame(time + offset), length:frame(length), lane, kind, ...meta});
    }
    add("lift",0,0,.28);
    add("dial",2,.21,1.27);
    time = 1.54;
    function digit(group, action) {
      const value = Number(c.number[group]) || 10;
      const winding = .23 + .023 * value;
      add("wind",0,0,winding,{group,value});
      time += winding + .06;
      for (let step=1; step<=value; step++) {
        add("pulse",0,0,.055,{group,step});
        add(action,1,.019,.131,{group,step});
        add("make",0,.06,.036,{group,step});
        time += .1;
      }
      time += .35;
    }
    digit(0,"rise");
    for (let port=1; port<=4; port++) {
      const blocked = c.trunks[port-1] === "1";
      add("hunt",1,0,.27,{port,blocked});
      time += .29;
      if (!blocked) {
        trunk = port;
        add("seize",1,0,.33,{port});
        time += .55;
        break;
      }
    }
    if (trunk) {
      digit(1,"level");
      digit(2,"rotate");
    }
    let outcome = trunk ? c.terminal : "congested";
    if (outcome === "busy" || outcome === "congested") {
      for (let i=0; i<3; i++) {add("busy",2,0,.5); time += 1;}
    } else {
      add("ring",2,0,2);
      if (outcome === "answer") {
        time += 2.48;
        add("answer",1,0,.33);
        const motif = [0,2,4,7,9,12,14,16,19,21];
        const digits = c.number.split("").map(n => motif[Number(n)]);
        digits.forEach((note,i) => add("voice",2,.18 + i*.52,1.20,{note,phrase:i+1}));
        time += 2.67;
      } else {
        time += 6;
        add("ring",2,0,2);
        time += 2.52;
      }
    }
    add("drop",1,0,.3);
    for (let i=0; i<4; i++) add("home",1,.16+i*.067,.19,{step:4-i});
    add("hook",0,.64,.28);
    events.sort((a,b)=>a.frame-b.frame);
    return {format:"selector-chimes/1", rate, channels:2, config:c, trunk, outcome,
      frames:frame(time+1.15),events};
  }
  function randomStream(seed) {
    let state = seed >>> 0;
    return () => { state = (Math.imul(1664525,state)+1013904223)>>>0; return state/4294967296; };
  }
  function render(score, solo = -1) {
    const left = new Float32Array(score.frames), right = new Float32Array(score.frames);
    const rand = randomStream(score.config.seed);
    for (const e of score.events) {
      const pan = [-.68,.55,-.05][e.lane];
      const a = Math.cos((pan+1)*Math.PI/4), b = Math.sin((pan+1)*Math.PI/4);
      const color = .96+.08*rand(), phase = rand()*tau;
      let previous = 0;
      const [f, g, amp, decay] = ({
        pulse:[1480,2710,.45,67], make:[2020,3470,.24,109], lift:[205,670,.48,25],
        hook:[132,398,.58,23], rise:[480+e.step*22,925,.38,34],
        level:[340+e.step*24,694,.39,32], rotate:[640+e.step*34,1120,.32,33],
        hunt:[e.blocked?222:590,e.blocked?407:935,.44,17],seize:[290,800,.43,18],
        answer:[130,740,.42,26], drop:[149,311,.53,19],home:[276+59*e.step,511,.29,31]
      })[e.kind] || [0,0,0,0];
      for (let i=0; i<e.length; i++) {
        const t = i/rate, end=(e.length-i-1)/rate;
        const noise=rand()*2-1, high = noise-previous;
        previous=noise;
        let s;
        if (["dial","busy","ring"].includes(e.kind)) {
          const hz = {dial:[350,440],busy:[480,620],ring:[440,480]}[e.kind];
          s=.11*(Math.sin(tau*hz[0]*t)+Math.sin(tau*hz[1]*t))*Math.min(1,t/.009,end/.016);
        } else if (e.kind === "voice") {
          const base=196*2**(e.note/12);
          s=.29*Math.exp(-2.85*t)*(Math.sin(tau*base*t)+.43*Math.sin(tau*(base*2.006)*t)
            +.19*Math.sin(tau*(base*4.012)*t))*Math.min(1,t/.009,end/.07);
        } else if (e.kind === "wind") {
          const z=i/e.length, tooth = (.5+.5*Math.sin(tau*(12*t+38*t*z)))**8;
          s=(.09*high+.055*Math.sin(tau*310*t))*tooth*Math.sin(Math.PI*z);
        } else {
          s=amp*Math.exp(-decay*t)*(.43*Math.sin(tau*f*color*t)
            +.23*Math.sin(tau*g*color*t+phase)+.55*high*Math.exp(-94*t))
            *Math.min(1,t/.0007,end/.012);
        }
        // Advance the same noise stream in every mix to keep isolated tracks phase-aligned.
        if (solo !== -1 && solo !== e.lane) continue;
        const j=e.frame+i;
        left[j]+=s*a; right[j]+=s*b;
        // A small cross-room reflection is confined to the selector mechanism.
        if(e.lane===1 && j+613<score.frames){left[j+613]+=s*.16;right[j+431]+=s*.08;}
      }
    }
    return [left,right];
  }
  function wav(score, channels=render(score)) {
    const bytes=new Uint8Array(44+score.frames*4), v=new DataView(bytes.buffer);
    function id(i,s){for(const ch of s)bytes[i++]=ch.charCodeAt(0);}
    id(0,"RIFF"); v.setUint32(4,bytes.length-8,true); id(8,"WAVE"); id(12,"fmt ");
    v.setUint32(16,16,true); v.setUint16(20,1,true); v.setUint16(22,2,true);
    v.setUint32(24,rate,true); v.setUint32(28,rate*4,true); v.setUint16(32,4,true);
    v.setUint16(34,16,true); id(36,"data"); v.setUint32(40,bytes.length-44,true);
    for(let i=0;i<score.frames;i++)for(let ch=0;ch<2;ch++) {
      const sample = Math.max(-1,Math.min(1,channels[ch][i]));
      v.setInt16(44+(i*2+ch)*2,Math.round(sample*32767),true);
    }
    return bytes;
  }
  const api = {rate,defaults,names,compile,render,wav};
  if(typeof module!=="undefined" && module.exports) module.exports=api;
  else root.Switchboard=api;
})(globalThis);
