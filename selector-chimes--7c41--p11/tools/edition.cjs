const fs=require("node:fs"), path=require("node:path");
const {compile,wav,defaults}=require("../engine.js");
const dir=path.join(__dirname,"..","editions");
const score=compile(defaults);
fs.writeFileSync(path.join(dir,"407-night-call.wav"),wav(score));
fs.writeFileSync(path.join(dir,"407-score.json"),JSON.stringify(score,null,2)+"\n");
