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
        '$p=New-Object System.Media.SoundPlayer($env:MENSUR_AUDIO); $p.PlaySync()']]
    :[['aplay','-q',file],['paplay',file],['ffplay','-nodisp','-autoexit','-loglevel','quiet',file]];
  for (const [exe,...args] of players) {
    const p=spawnSync(exe,args,{stdio:'ignore',env:{...process.env,MENSUR_AUDIO:file}});
    if (p.status===0) {
      fs.rmSync(temp,{recursive:true,force:true});
      return 'Played '+key+'.';
    }
  }
  return 'Open the rendered audio in your player: '+file;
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
