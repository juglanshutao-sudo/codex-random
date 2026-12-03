'use strict';

const fs = require('node:fs');
const path = require('node:path');
const {defaults,config} = require('./sideband');
const {caseFiles,studyFiles} = require('./study');

const {priorFiles} = require('./priors');
const {boundaryFiles} = require('./boundary');
const commands={study:studyFiles,priors:priorFiles,boundary:boundaryFiles};
const help = [
  'node cli.js case --out NEW_DIR [--fm 5] [--n 923] [--start 37] ...',
  'node cli.js study --out NEW_DIR',
  'node cli.js priors --out NEW_DIR',
  'node cli.js boundary --out NEW_DIR',
  'case numeric options: ' + Object.keys(defaults).join(', '),
  'Frequencies: Hz. Phases: radians. n, start: sample counts.',
  'noise: additive Gaussian standard deviation. trim: fraction removed at EACH end.',
  'fitFc, fitFm and fitPc: assumed frequencies and carrier phase; fitDelay: model clock offset in seconds. See README.md.'
].join('\n');
function main(args) {
  if (!args.length || args.includes('--help')) { console.log(help); return; }
  const [cmd,...tokens]=args;
  if (cmd!=='case' && !Object.hasOwn(commands,cmd)) throw Error('Expected case, study, priors or boundary. See --help.');
  let out=null;
  const input={};
  for (let i=0; i<tokens.length; i+=2) {
    const [flag,value]=tokens.slice(i,i+2);
    if (!flag.startsWith('--') || value===undefined || !value.trim() || value.startsWith('--')) throw Error('Expected --option value');
    const key=flag.slice(2);
    if (key==='out') {
      if (out!==null) throw Error('Duplicate --out');
      out=value;
    } else {
      if (cmd!=='case' || !Object.hasOwn(defaults,key)) throw Error('Unknown option '+flag);
      if (Object.hasOwn(input,key)) throw Error('Duplicate '+flag);
      input[key]=Number(value);
    }
  }
  if (out===null) throw Error('Supply --out NEW_DIR');
  const target=path.resolve(out);
  if (fs.existsSync(target)) throw Error('Output already exists: '+target);
  if (cmd==='case') config(input);
  const files=cmd==='case' ? caseFiles(input) : commands[cmd]();
  fs.mkdirSync(target);
  const written=[];
  try {
    for (const [name,data] of Object.entries(files)) {
      const destination=path.join(target,name);
      const fd=fs.openSync(destination,'wx');
      written.push(destination);
      try {fs.writeFileSync(fd,data);} finally {fs.closeSync(fd);}
    }
  } catch (error) {
    // Remove only files this invocation finished writing, leaving external additions intact.
    for (const destination of written) {
      try {fs.unlinkSync(destination);} catch {}
    }
    try {fs.rmdirSync(target);} catch {}
    throw error;
  }
  if (cmd==='case') {
    const s=JSON.parse(files['case.json']);
    console.log('Lower sideband: '+s.terms[2].signedHz+' Hz ('+s.terms[2].kind+'); Hilbert RMSE '+s.rmse.hilbert.all.toPrecision(6)+'; fit RMSE '+s.rmse.fit.all.toPrecision(6)+'; rank '+s.fit.rank+'/3');
  }
  console.log('Wrote '+Object.keys(files).join(', ')+' to '+target);
}

module.exports = {main};
if (require.main===module) {
  try {main(process.argv.slice(2));}
  catch (error) {console.error('sideband-fold: '+error.message); process.exitCode=2;}
}
