'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const {readMidi,readWave}=require('./verify.cjs');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'mensur-cli-'));
const cli=path.join(__dirname,'cli.cjs');
// Regular file descriptors also work in environments that restrict socket-pair creation.
function run(args,input='',env=process.env,executable=process.execPath) {
  const paths=['stdin','stdout','stderr'].map(name=>path.join(dir,name));
  fs.writeFileSync(paths[0],input);
  const fds=paths.map((file,i)=>fs.openSync(file,i===0?'r':'w'));
  try {
    const command=executable===process.execPath?[cli,...args]:args;
    const result=spawnSync(executable,command,{cwd:dir,stdio:fds,env});
    if (result.error) throw result.error;
    return {status:result.status,stdout:fs.readFileSync(paths[1],'utf8'),stderr:fs.readFileSync(paths[2],'utf8')};
  } finally { for(const fd of fds) fs.closeSync(fd); }
}
function realPlayerChecks() {
  assert.equal(process.platform,'linux','--audio uses the Linux SDL ALSA and disk drivers');
  const player=(process.env.PATH || '').split(path.delimiter)
    .map(p=>path.join(p,'ffplay')).find(p=>fs.existsSync(p));
  assert.ok(player,'Install ffplay with the SDL ALSA and disk drivers for this test.');
  const bin=path.join(dir,'players'), audioTmp=path.join(dir,'audio');
  fs.mkdirSync(bin); fs.mkdirSync(audioTmp);
  fs.symlinkSync(fs.realpathSync(player),path.join(bin,'ffplay'));
  const env={...process.env,PATH:bin,TMPDIR:audioTmp,SDL_AUDIODRIVER:'alsa',ALSA_CONFIG_PATH:'/dev/null'};
  const original=path.join(__dirname,'examples','reed');
  const raw=run(['-nostats','-nodisp','-autoexit','-loglevel','error',path.join(original,'a.wav')],'',env,player);
  assert.equal(raw.status,0,raw.stderr);assert.match(raw.stderr,/audio open failed/i);
  console.log('Real SDL/ALSA: ffplay exit '+raw.status+'; '+raw.stderr.split('\n').find(s=>/audio open failed/i.test(s)));

  function fallback(commands,expected,label) {
    const completed=run(['shell'],commands.concat('quit','').join('\n'),env);
    assert.equal(completed.status,0,completed.stderr);
    const messages=completed.stdout.split('\n').filter(l=>l.startsWith('Playback unavailable (ffplay:'));
    assert.equal(messages.length,expected.length);
    assert.ok(messages.every(l=>l.includes('audio open failed')));
    assert.doesNotMatch(completed.stdout,/Playback finished:/);
    const paths=completed.stdout.split('\n').filter(l=>l.startsWith('WAV saved: ')).map(l=>l.slice(11));
    assert.equal(paths.length,expected.length);
    for (const [i,file] of paths.entries()) {
      assert.ok(path.isAbsolute(file),'usable fallback path');
      assert.deepEqual(fs.readFileSync(file),fs.readFileSync(expected[i]));
      assert.deepEqual(fs.readdirSync(path.dirname(file)),[path.basename(file)]);
      console.log(label+' '+path.basename(file)+': retained WAV matches export, '+fs.statSync(file).size+' bytes');
    }
  }
  fallback(['listen a','listen b','listen mix'],['a','b','mix'].map(k=>path.join(original,k+'.wav')),'Reed');
  const compose=['source D4/m F4/m','tempo 300','transpose b -12'];
  fallback([...compose,'export short','listen mix'],[path.join(dir,'short','mix.wav')],'New two-sign score');

  const disk=path.join(dir,'speaker.raw');
  const confirmed=run(['shell'],[...compose,'listen mix','quit',''].join('\n'),
    {...env,SDL_AUDIODRIVER:'disk',SDL_DISKAUDIOFILE:disk});
  assert.equal(confirmed.status,0,confirmed.stderr);assert.match(confirmed.stdout,/Playback finished: mix\./);
  assert.doesNotMatch(confirmed.stdout,/WAV saved:|Playback unavailable/);
  const sink=fs.readFileSync(disk);
  assert.ok(sink.length>=10000 && sink.some(x=>x!==0),'real ffplay/SDL wrote non-silent output');
  assert.equal(fs.readdirSync(audioTmp).length,4,'failed renders remain; successful render was cleaned up');
  console.log('New two-sign score: real ffplay/SDL disk playback completed; non-silent backend output, '+sink.length+' bytes');
}
try {
  const probe=run(['shell'],'at 25\nat 26\nat 26.5\nat 28\nat 35\nquit\n');
  assert.equal(probe.status,0,probe.stderr);
  const observations=probe.stdout.slice(probe.stdout.indexOf('At 25:')).trim().split('\n');
  assert.deepEqual(observations,[
    'At 25: A #11 D4 on / B #9 G3 on  MEET','Containing slice [25,28); A-B 7 st',
    'At 26: A #11 D4 hold / B #9 G3 hold','Containing slice [25,28); A-B 7 st',
    'At 26.5: A #11 D4 hold / B #9 G3 hold','Containing slice [25,28); A-B 7 st',
    'At 28: A #11 D4 hold / B #10 D3 on','Containing slice [28,29); A-B 12 st',
    'At 35: both voices have ended.'
  ]);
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
  if(process.argv.includes('--audio')) realPlayerChecks();
  console.log('PASS | CLI stdin edits, save/open in a second process, edited WAV/MIDI reload, duplicate export protection, input error recovery, MIDI-only export');
} finally {fs.rmSync(dir,{recursive:true,force:true});}
