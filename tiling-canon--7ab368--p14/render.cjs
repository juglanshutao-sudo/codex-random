/* Render a saved Interlock project or one of the three original pieces. */
const fs=require('node:fs'),path=require('node:path'),C=require('./canon.js');
function render(input,destination){
  const s=/^preset:[0-2]$/.test(input)?C.preset(Number(input.at(-1))):C.project(JSON.parse(fs.readFileSync(input,'utf8')));
  fs.mkdirSync(destination,{recursive:true});
  const write=(name,data)=>fs.writeFileSync(path.join(destination,name),data);
  write('project.interlock.json',JSON.stringify(s,null,2)+'\n');
  write('score.svg',C.score(s));write('mix.wav',C.wav(C.synth(s)));
  write('cover.json',JSON.stringify(C.certificate(s),null,2)+'\n');
  write('events.json',JSON.stringify(C.events(s),null,2)+'\n');
  console.log(JSON.stringify({title:s.title,n:s.n,voices:s.phases.length,bpm:s.bpm,loops:s.loops,frames:C.events(s).frames}));
}
if(process.argv.length!==4){console.error('node render.cjs preset:0|project.interlock.json OUTPUT_DIRECTORY');process.exitCode=2;}
else try{render(process.argv[2],process.argv[3]);}catch(e){console.error(e.message);process.exitCode=1;}
