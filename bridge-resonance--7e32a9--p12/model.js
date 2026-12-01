'use strict';
(function (root) {
    const rate = 48000;
    const presets = [
        {time:0,string:0,strength:.86}, {time:.36,string:1,strength:.67},
        {time:.78,string:0,strength:.57}, {time:1.12,string:1,strength:.82},
        {time:1.62,string:0,strength:.69}
    ];
    function validate(input) {
        const bounded = (value, lo, hi) => Number.isFinite(value) && value >= lo && value <= hi;
        if (!input || input.version !== 1 || !Array.isArray(input.pitches)
            || input.pitches.length !== 2 || input.pitches.some(hz => !bounded(hz, 70, 620))
            || !bounded(input.coupling, 0, .75) || !bounded(input.loss, .98, .9999)
            || !Array.isArray(input.events) || input.events.length > 48) {
            throw new Error('Expected a version 1 phrase within the instrument limits.');
        }
        const events = input.events.map((event) => {
            if (!event || !bounded(event.time, 0, 8) || ![0,1].includes(event.string)
                || !bounded(event.strength, .05, 1)) {
                throw new Error('A pluck must use string A or B, 0–8 seconds, and 0.05–1 strength.');
            }
            return {time:event.time, string:event.string, strength:event.strength};
        }).sort((a,b) => a.time-b.time);
        return {version:1,pitches:[...input.pitches],coupling:input.coupling,loss:input.loss,events};
    }
    function scatter(a,b,angle) {
        const c=Math.cos(angle);
        const s=Math.sin(angle);
        return [c*a+s*b, -s*a+c*b];
    }
    function makeString(frequency) {
        const length=Math.round(rate/(2*frequency));
        return {inbound:new Float64Array(length),outbound:new Float64Array(length),cursor:0,length};
    }
    function pluck(string,strength) {
        const {inbound,outbound,cursor,length}=string;
        for (let offset=0; offset<length; offset++) {
            const position=(offset+.5)/length;
            const shape=position<.23?position/.23:(1-position)/.77;
            const index=(cursor+offset)%length;
            inbound[index]+=strength*.31*shape;
            outbound[index]-=strength*.31*shape;
        }
    }
    function render(input) {
        const {pitches,coupling,loss,events}=validate(input);
        const strings=pitches.map(makeString);
        const tuned=strings.map(s=>rate/(2*s.length));
        const frames=Math.round(rate*(events.at(-1)?.time ?? 0)) + Math.round(rate*2.4);
        const channels=tuned.map(()=>new Float32Array(frames));
        const peak=[0,0];
        const cosine=Math.cos(coupling), sine=Math.sin(coupling);
        let eventIndex=0;
        for (let i=0; i<frames; i++) {
            while (eventIndex<events.length && Math.round(events[eventIndex].time*rate)===i) {
                const event=events[eventIndex++];
                pluck(strings[event.string],event.strength);
            }
            const [a,b]=strings;
            const av=a.inbound[a.cursor], bv=b.inbound[b.cursor];
            const aBridge=cosine*av+sine*bv;
            const bBridge=-sine*av+cosine*bv;
            for (let j=0; j<2; j++) {
                const string=strings[j];
                const {cursor,inbound,outbound,length}=string;
                const outgoing=j===0?aBridge:bBridge;
                inbound[cursor]=-outbound[cursor]*loss;
                outbound[cursor]=-outgoing*loss;
                string.cursor=(cursor+1)%length;
                const sample=Math.tanh(1.5*outgoing);
                peak[j]=Math.max(peak[j],Math.abs(sample));
                channels[j][i]=sample;
            }
        }
        return {rate,channels,tuned,frames,peak};
    }
    function wav({rate,channels,frames}) {
        const view=new DataView(new ArrayBuffer(44+frames*4));
        const chars=(at,s)=>[...s].forEach((char,i)=>view.setUint8(at+i,char.charCodeAt(0)));
        chars(0,'RIFF'); view.setUint32(4,36+frames*4,true); chars(8,'WAVEfmt ');
        view.setUint32(16,16,true); view.setUint16(20,1,true); view.setUint16(22,2,true);
        view.setUint32(24,rate,true); view.setUint32(28,rate*4,true);
        view.setUint16(32,4,true); view.setUint16(34,16,true);
        chars(36,'data'); view.setUint32(40,frames*4,true);
        for (let i=0; i<frames; i++) for (let c=0; c<2; c++) {
            view.setInt16(44+i*4+c*2,Math.round(32767*channels[c][i]),true);
        }
        return new Uint8Array(view.buffer);
    }
    const api={rate,presets,validate,scatter,render,wav};
    if (typeof module==='object') module.exports=api;
    else root.Bridge=api;
})(globalThis);
