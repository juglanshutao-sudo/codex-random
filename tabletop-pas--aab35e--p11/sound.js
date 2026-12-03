'use strict';
const PasSound = (() => {
  function ticks(S) {
    const times=new Set(Array.from({length:S.total},(_,i)=>i));
    for(const e of S.events) times.add(e.begin);
    return [...times].sort((a,b)=>a-b).map(beat=>({
      beat, hz: beat%4===0 ? 660 : beat%1===0 ? 420 : 900,
      gain: beat%4===0 ? .35 : beat%1===0 ? .22 : .15,
      duration:beat%4===0 ? .095 : .06
    }));
  }
  function schedule(ctx,tick,start) {
    const osc=ctx.createOscillator(), vol=ctx.createGain();
    osc.type='sine';
    osc.frequency.setValueAtTime(tick.hz,start);
    vol.gain.setValueAtTime(.0001,start);
    vol.gain.exponentialRampToValueAtTime(tick.gain,start+.003);
    vol.gain.exponentialRampToValueAtTime(.0001,start+tick.duration);
    osc.connect(vol).connect(ctx.destination);
    osc.start(start);osc.stop(start+tick.duration+.005);
    osc.onended=()=>{osc.disconnect();vol.disconnect()};
    return osc;
  }
  function wav(S,version) {
    const hz=8000, length=Math.round(S.seconds(S.total,version)*hz);
    const bytes=new ArrayBuffer(44+2*length), view=new DataView(bytes);
    const tag=(index,s)=>[...s].forEach((c,i)=>view.setUint8(index+i,c.charCodeAt(0)));
    tag(0,'RIFF');view.setUint32(4,36+2*length,true);tag(8,'WAVE');
    tag(12,'fmt ');view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,1,true);
    view.setUint32(24,hz,true);view.setUint32(28,2*hz,true);view.setUint16(32,2,true);view.setUint16(34,16,true);
    tag(36,'data');view.setUint32(40,2*length,true);
    for(const tick of ticks(S)) {
      const begin=Math.round(S.seconds(tick.beat,version)*hz);
      const size=Math.min(Math.ceil(tick.duration*hz),length-begin);
      for(let i=0;i<size;i++) {
        const t=i/hz, envelope=Math.min(1,t/.003)*Math.exp(-7*t/tick.duration);
        view.setInt16(44+(begin+i)*2,Math.round(32767*tick.gain*envelope*Math.sin(2*Math.PI*tick.hz*t)),true);
      }
    }
    return bytes;
  }
  return {ticks,schedule,wav};
})();
if(typeof module!=='undefined' && module.exports) module.exports = PasSound;
