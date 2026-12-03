// Write a browser-independent RGB24 stream to stdout for ffmpeg.
const fs=require('node:fs'),path=require('node:path'),{once}=require('node:events');
const P=require('../core.js');
async function main(){
  const scene=P.loadScene(JSON.parse(fs.readFileSync(process.argv[2]||path.join(__dirname,'../examples/the-last-window.json'),'utf8')));
  for(let frame=0;frame<scene.frames;frame++){
    const {pins,tilt}=P.sample(scene,frame), rgba=P.render(pins,tilt), rgb=Buffer.alloc(P.WIDTH*P.HEIGHT*3);
    for(let i=0,j=0;i<rgba.length;i+=4,j+=3){rgb[j]=rgba[i];rgb[j+1]=rgba[i+1];rgb[j+2]=rgba[i+2];}
    if(!process.stdout.write(rgb))await once(process.stdout,'drain');
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
