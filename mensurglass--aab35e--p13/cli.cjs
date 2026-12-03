#!/usr/bin/env node
'use strict';
const fs=require('node:fs'), path=require('node:path'), os=require('node:os');
const readline=require('node:readline');
const {spawnSync}=require('node:child_process');
const {session}=require('./lib/session.cjs');
const {validate}=require('./lib/score.cjs');
const DEFAULT=path.join(__dirname,'examples','reed','score.json');

function save(file,data) {
  const parent=path.dirname(path.resolve(file));
  fs.mkdirSync(parent,{recursive:true});
  const stage=fs.mkdtempSync(path.join(parent,'.mensur-save-'));
  try {
    const temp=path.join(stage,'score.json');
    fs.writeFileSync(temp,data);
    fs.renameSync(temp,file);
  } finally { fs.rmSync(stage,{recursive:true,force:true}); }
}
function writeExport(directory,files) {
  const target=path.resolve(directory), parent=path.dirname(target);
  if (fs.existsSync(target)) throw new Error('Choose a new directory for this export.');
  fs.mkdirSync(parent,{recursive:true});
  const stage=fs.mkdtempSync(path.join(parent,'.mensur-export-'));
  try {
    for (const [file,data] of Object.entries(files)) fs.writeFileSync(path.join(stage,file),data);
    fs.renameSync(stage,target);
  } finally { fs.rmSync(stage,{recursive:true,force:true}); }
}
function listen(key,data) {
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),'mensurglass-'));
  const file=path.join(temp,key+'.wav');
  fs.writeFileSync(file,data);
  const players=process.platform==='darwin'?[['afplay',file]]:process.platform==='win32'
    ?[['powershell','-NoProfile','-Command',
        "$ErrorActionPreference='Stop'; $p=New-Object System.Media.SoundPlayer($env:MENSUR_AUDIO); $p.PlaySync()"]]
    :[['aplay','-q',file],['paplay',file],['ffplay','-nodisp','-autoexit','-nostats','-loglevel','error',file]];
  const log=path.join(temp,'player.log');
  const byteRate=new DataView(data.buffer,data.byteOffset,data.byteLength).getUint32(28,true);
  const timeout=Math.ceil((data.length-44)*1000/byteRate)+5000;
  let reason='no local player available';
  for (const [exe,...args] of players) {
    // SDL can reject the audio device after ffplay starts and still return status zero.
    const stderr=fs.openSync(log,'w');
    let result;
    try {
      result=spawnSync(exe,args,{stdio:['ignore','ignore',stderr],timeout,killSignal:'SIGKILL',
        env:{...process.env,MENSUR_AUDIO:file}});
    } finally { fs.closeSync(stderr); }
    if (result.error?.code==='ENOENT') continue;
    const lines=fs.readFileSync(log,'utf8').trim().split(/\r?\n/);
    const deviceError=exe==='ffplay' && lines.find(line=>
      /audio open failed|failed to open (?:file|audio)|no audio device|could not initialize SDL/i.test(line));
    if (!result.error && result.status===0 && !deviceError) {
      fs.rmSync(temp,{recursive:true,force:true});
      return 'Playback finished: '+key+'.';
    }
    reason=exe+': '+(deviceError || result.error?.message || lines.at(-1) || 'exit '+result.status);
  }
  fs.rmSync(log,{force:true});
  return 'Playback unavailable ('+reason+').\nWAV saved: '+file;
}
const io={save,export:writeExport,listen,open:file=>JSON.parse(fs.readFileSync(file,'utf8'))};
function main(args) {
  const [mode='shell',scorePath=DEFAULT,...rest]=args;
  if (mode==='--help' || mode==='help') {
    console.log('node cli.cjs shell [score.json]\nnode cli.cjs show [score.json]\nnode cli.cjs export|export-midi score.json new-directory\nShell commands: HELP');
    return;
  }
  const app=session(validate(io.open(scorePath)),io);
  if (mode==='shell') {
    if (rest.length) throw new Error('Usage: shell [score.json]');
    console.log(app.command('show'));
    const tty=Boolean(process.stdin.isTTY && process.stdout.isTTY);
    if (tty) console.log('HELP lists commands. Try TABLE or RULES 8.');
    const rl=readline.createInterface({input:process.stdin,output:process.stdout,terminal:tty});
    let failed=false;
    if (tty) { rl.setPrompt('mensur> '); rl.prompt(); }
    rl.on('line',line=>{
      if (/^(quit|exit)$/i.test(line.trim())) return rl.close();
      try { console.log(app.command(line)); }
      catch (err) { console.error('Error: '+err.message); failed=true; }
      if (tty) rl.prompt();
    });
    rl.on('close',()=>{ if (!tty&&failed) process.exitCode=1; });
  } else if (mode==='show' && !rest.length) {
    console.log(app.command('show'));
  } else if (['export','export-midi'].includes(mode) && rest.length===1) {
    console.log(app.command(mode+' '+rest[0]));
  } else throw new Error('Use --help for command syntax.');
}
if (require.main===module) {
  try { main(process.argv.slice(2)); } catch(err) { console.error('Error: '+err.message); process.exitCode=1; }
}
module.exports={main};
