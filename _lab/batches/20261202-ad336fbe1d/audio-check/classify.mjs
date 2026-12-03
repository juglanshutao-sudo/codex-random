import {pipeline,env} from '@huggingface/transformers';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
env.allowRemoteModels=false;
const model = path.resolve(process.argv[2]);
const paths=process.argv.slice(3);
const prompts=["a busy kitchen with sizzling food, utensils, and dishes","a harbor with water, ropes, boats, and distant horns"];
const detector=await pipeline("zero-shot-audio-classification",model,{dtype:"q8",device:"cpu",session_options:{intraOpNumThreads:2,interOpNumThreads:1}});
for(const audio of paths){
  const buffer=fs.readFileSync(audio);
  const window=48000*10*4;
  for(let offset=0;offset+window<=buffer.length;offset+=window){
    const start=offset/192000;
    const pcm=buffer.subarray(offset,offset+window);
    const floats=new Float32Array(pcm.buffer.slice(pcm.byteOffset,pcm.byteOffset+pcm.byteLength));
    const scores=await detector(floats,prompts);
    console.log(JSON.stringify({file:path.basename(audio),start_s:start,seconds:10,scores}));
  }
}
