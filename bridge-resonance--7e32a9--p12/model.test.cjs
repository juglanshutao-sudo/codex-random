const assert = require('node:assert/strict');
const test = require('node:test');
const m = require('./model.js');
const phrase = {version:1, pitches:[196,293.66], coupling:0.22, loss:0.995,
    events:[{time:0,string:0,strength:0.9}]};
test('scattering preserves instantaneous energy', () => {
    const waves = [[0,0],[0,1],[1,0],[-3,7],[0.37,0.23]];
    for (const [x,y] of waves) {
        const [a,b] = m.scatter(x,y,0.58);
        assert.ok(Math.abs(a*a+b*b-x*x-y*y)<1e-12);
    }
});
test('energy crosses to a silent string only via coupling', () => {
    const connected = m.render(phrase);
    const dry = m.render({...phrase, coupling:0});
    assert.equal(dry.peak[1],0);
    assert.ok(connected.peak[1]>0.015);
    assert.ok(connected.peak[1]<connected.peak[0]);
    assert.deepEqual(m.wav(connected),m.wav(m.render(phrase)));
});
test('round-trip delay predicts fundamental and WAV declares actual data', () => {
    const result = m.render({...phrase,coupling:0});
    assert.ok(Math.abs(result.tuned[0]-196)<2);
    const out=m.wav(result);
    const v=new DataView(out.buffer);
    assert.equal(new TextDecoder().decode(out.slice(0,4)),'RIFF');
    assert.equal(v.getUint32(24,true),48000);
    assert.equal(v.getUint16(22,true),2);
    assert.equal(v.getUint32(40,true),out.length-44);
});
test('invalid phrase and empty output handled explicitly', () => {
    assert.throws(()=>m.render({...phrase, events:[{time:0,string:2,strength:1}]}));
    assert.equal(m.render({...phrase,events:[]}).peak[0],0);
});
