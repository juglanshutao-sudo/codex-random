'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const {readMidi,readWave}=require('./verify.cjs');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'mensur-cli-'));
const cli=path.join(__dirname,'cli.cjs');
const run=(args,input)=>spawnSync(process.execPath,[cli,...args],{cwd:dir,input,encoding:'utf8'});
try {
  const out=run(['shell'],'rules 8\ninsert 7 E4/m\nat 26\nsave edited reed.json\nexport performance\nquit\n');
  assert.equal(out.status,0,out.stderr);assert.match(out.stdout,/ternary b with s; 6-2/);
  assert.match(out.stdout,/Target A #11 @26 \/ B #9 @26  TOGETHER/);
  const opened=run(['show','edited reed.json']);assert.equal(opened.status,0,opened.stderr);
  assert.match(opened.stdout,/A #11 @26/);
  const decoded=readMidi(fs.readFileSync(path.join(dir,'performance','mix.mid')));
  assert.equal(decoded.tracks[1].notes[11].start,26*96);
  assert.equal(decoded.tracks[2].notes[9].start,26*96);
  const wav=readWave(fs.readFileSync(path.join(dir,'performance','mix.wav')));
  assert.equal(wav.frames,Math.round(36*357143*11025/1000000));
  const duplicate=run(['export','edited reed.json','performance']);
  assert.equal(duplicate.status,1);assert.match(duplicate.stderr,/new directory/);
  const bad=run(['shell'],'source [D4/s F4/s\nshow\nquit\n');
  assert.equal(bad.status,1);assert.match(bad.stderr,/Unclosed group/);assert.match(bad.stdout,/Target A #11 @25/);
  const solo=run(['export-midi','edited reed.json','midi only']);assert.equal(solo.status,0,solo.stderr);
  assert.deepEqual(fs.readdirSync(path.join(dir,'midi only')).sort(),
    ['a.mid','b.mid','intervals.txt','mix.mid','rules.txt','score.json']);
  console.log('PASS | CLI stdin edits, save/open in a second process, edited WAV/MIDI reload, duplicate export protection, input error recovery, MIDI-only export');
} finally {fs.rmSync(dir,{recursive:true,force:true});}
