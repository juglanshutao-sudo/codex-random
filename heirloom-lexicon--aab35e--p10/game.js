/* Original rules and data for 遗词渡口. Works as a classic browser script and under CommonJS. */
const Ferry = (function makeGame(){
"use strict";
const ports=[
 {name:"苇湾",forms:["鼓腹陶罐","方肩陶瓶","扁身水壶"],marks:["三点纹","波浪纹"],seals:["圆珠盖","横栓盖"],roots:[["lo","ta","mi"],["sa","ve"],["nu","ki"]],mask:1,seed:41},
 {name:"雾屿",forms:["鱼腹木箱","六角匣","梯形箩"],marks:["双叶纹","格眼纹"],seals:["绳环","交结"],roots:[["ru","pe","jo"],["fi","mo"],["zu","ha"]],mask:5,seed:73}
];
const modes={weave:"拼根",drift:"散词",merge:"合称"};
// Serial order is deliberately independent of the three visual features.
const permutation=[5,10,0,7,9,3,11,4,1,8,6,2];
const all=Array.from({length:12},(_,i)=>i);
const code=id=>String.fromCharCode(65+id);
function attrs(id){const v=permutation[id];return [Math.floor(v/4),Math.floor(v/2)%2,v%2]}
function setup(port,mode,seed){
 if(!Number.isInteger(port)||!ports[port]||!Object.hasOwn(modes,mode)||!Number.isInteger(seed)||seed<0||seed>999999)throw Error("港口、词策或种子越界");
}
function shuffle(items,seed){
 let n=seed>>>0;const result=items.slice();
 for(let i=result.length-1;i>0;i--){n=(Math.imul(1664525,n)+1013904223)>>>0;const k=Math.floor((n/4294967296)*(i+1));[result[k],result[i]]=[result[i],result[k]]}
 return result;
}
function plan(mask){if(!Number.isInteger(mask)||mask<1||mask>6)throw Error("种子名签组越界");return all.filter(id=>{const [shape,mark,seal]=attrs(id);return (mark^seal)===((mask>>shape)&1)})}
function packet(words,ids){
 if(!Array.isArray(words)||words.length!==12||words.some(w=>typeof w!=="string"||!w.trim()))throw Error("需要十二个有效名字");
 if(!Array.isArray(ids)||ids.length!==6||new Set(ids).size!==6||ids.some(i=>!all.includes(i)))throw Error("请选择六件各异的货物");
 return ids.map(id=>({id,word:words[id]}));
}
const heads=["ba","da","fe","gi","hu","ke","lu","ma","ni","po","ra","si"];
const tails=["l","m","n","r","s","v","z"];
function nicknames(seed){
 const syllables=heads.flatMap(a=>tails.map(b=>a+b));return shuffle(syllables,seed).slice(0,12);
}
function founder(port,mode,seed){
 const roots=ports[port].roots;const random=nicknames(seed);
 return all.map(id=>{const a=attrs(id);if(mode==="merge")return roots[0][a[0]];if(mode==="drift")return random[id];return a.map((x,j)=>roots[j][x]).join("-")});
}
// Receiver sees only six pairs. Source IDs on each edge are actual choices made by this policy.
function learn(port,mode,tags,seed){
 const invented=[["avi","edo","uma"],["iri","ona"],["uli","eya"]];const carried=new Set(tags.map(t=>t.word));
 const spare=shuffle(heads.flatMap(a=>tails.map(b=>a+b)),seed+19).filter(w=>!carried.has(w));
 return all.map(id=>{
  const known=tags.find(t=>t.id===id);
  if(known)return {word:known.word,edges:[{id:known.id,kind:"整名沿用"}]};
  if(mode==="drift")return {word:spare.pop(),edges:[]};
  const a=attrs(id);const count=mode==="merge"?1:3;const terms=[];const edges=[];
  for(let pos=0;pos<count;pos++){
   const matching=tags.filter(t=>attrs(t.id)[pos]===a[pos]&&t.word.split("-").length===count);
   const values=new Set(matching.map(t=>t.word.split("-")[pos]));
   if(values.size===1){const term=matching[0].word.split("-")[pos];terms.push(term);edges.push({id:matching[0].id,kind:"取根 "+term})}
   else{terms.push(invented[pos][a[pos]])}
  }
  return {word:terms.join("-"),edges};
 });
}
function orders(tags,words,seed){
 const seen=tags.map(t=>t.id);const unseen=all.filter(i=>!seen.includes(i));
 const targets=shuffle([...shuffle(seen,seed+101).slice(0,2),...shuffle(unseen,seed+687).slice(0,2)],seed+1187);
 return targets.map(id=>({id,word:words[id],seen:seen.includes(id)}));
}
function guess(word,memory,tags,seed){
 const exact=all.filter(i=>memory[i].word===word);const unseen=all.filter(i=>!tags.some(t=>t.id===i));
 return shuffle(exact.length?exact:unseen,seed)[0];
}
function score(orders,answers){
 if(orders.length!==4||answers.length!==4||answers.some(i=>!all.includes(i)))throw Error("四次指认必须完整");
 const out={seen:0,unseen:0};orders.forEach((q,i)=>{if(q.id===answers[i])out[q.seen?"seen":"unseen"]++});return out;
}
function simulate(port=0,mode="weave",seed=41){
 setup(port,mode,seed);let words=founder(port,mode,seed);let ids=plan(ports[port].mask);const archive=[words.slice()];const rounds=[];
 for(let g=1;g<=3;g++){
  const base=seed+g*3187;const tags=packet(words,ids);const q=orders(tags,words,base);
  const memory=learn(port,mode,tags,base+77);const answers=q.map((o,k)=>guess(o.word,memory,tags,base+k*717+11));
  words=memory.map(r=>r.word);const next=plan(1+((seed+g*7)%6));
  rounds.push({tags,orders:q,answers,score:score(q,answers),edges:memory.map(r=>r.edges),next});archive.push(words.slice());ids=next;
 }
 return {port,mode,seed,archive,rounds};
}
return {ports,modes,all,code,attrs,plan,packet,founder,learn,orders,guess,score,simulate};
})();
if (typeof module !== 'undefined' && module.exports) module.exports = Ferry;
