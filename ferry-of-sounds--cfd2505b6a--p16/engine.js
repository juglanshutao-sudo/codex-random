"use strict";
// Each word is a sequence of sound tokens. A single rule always reads a snapshot.
const Ferry = (() => {
  const rules = {
    lift: ["末音抬升", "e", "i", "", "#", "词尾的 e 变成 i"],
    arch: ["细音擦化", "k", "ch", "", "i", "i 前面的 k 变成 ch"],
    hiss: ["细音嘶化", "k", "s", "", "i", "i 前面的 k 变成 s"],
    round: ["末音圆唇", "i", "u", "", "#", "词尾的 i 变成 u"],
    hush: ["细音卷舌", "s", "sh", "", "i", "i 前面的 s 变成 sh"],
    onset: ["词首卷舌", "s", "sh", "#", "", "词首的 s 变成 sh"],
    close: ["尾鼻前移", "m", "n", "", "#", "词尾的 m 变成 n"],
    burst: ["词首塞擦", "t", "ts", "#", "", "词首的 t 变成 ts"],
    open: ["开音鼻移", "m", "n", "", "a", "a 前面的 m 变成 n"]
  };
  const ports = ["芦汊","石埠","雁湾"];
  // Recorded surface forms and the sealed answers are independently authored fixtures.
  // Each record: gloss, ancestral tokens, readings from the three contemporary ports.
  const cases = [
    {name:"芦汊的夜灯", target:0, lead:"灯匠留下三行读音。再向船工问一个词，辨清芦汊的音变先后。",
     cards:["arch","hiss","lift"], hint:"留意词尾，还有紧贴 i 的前一个音。",
     base:[
       ["芦灯","n e","ni","ni","ni"],
       ["篾针","k i","chi","chi","si"],
       ["短桨","s o m a","soma","soma","soma"]],
     ask:[
       ["浮标","m a k a","maka","maka","maka"],
       ["灯罩","s o k e","sochi","soki","sosi"],
       ["藤环","r a k i","rachi","rachi","rasi"]],
     seal:[
       ["缆扣","t a m u k e","tamuchi",["tamuki","tamusi","tamuchi"]],
       ["竹笼","k i r e","chiri",["chiri","kiri","siri"]]],
     ending:"夜灯升起。灯匠说的 sochi 留住了两次变化的交接处：先有末尾的 i，前面的 k 才能擦化。"},
    {name:"石埠的潮签", target:1, lead:"潮水漫上石阶。石埠船工的词尾变了，紧挨它的音是否还赶得上改变？",
     cards:["onset","round","hush"], hint:"找到同一个 s，比较它后面的 i 在词内还是词尾。",
     base:[
       ["沙纹","n a s i r a","nashira","nashira","nasira"],
       ["潮筹","t a r i","taru","taru","taru"],
       ["石阶","m u l a","mula","mula","mula"]],
     ask:[
       ["泥盆","p a l i","palu","palu","palu"],
       ["翻浪","s i m a","shima","shima","shima"],
       ["潮眼","n a s i","nashu","nasu","nasu"]],
     seal:[
       ["旧堰","m o s i","mosu",["moshu","mosu","mosi"]],
       ["浮沙","s i r i","shiru",["shiru","siru","shiri"]]],
     ending:"潮签归匣。词末 i 先圆唇，s 回头时已经面对 u；词内的 i 则仍能让 s 变成 sh。"},
    {name:"雁湾的空页", target:2, lead:"雁湾渡簿有一页空白。也许能写下新读音，却写不下唯一的历史。",
     cards:["close","open","burst"], hint:"两次变化瞄准不同音位。挑一个首尾都可能变化的词试试。",
     base:[
       ["苇结","r a m","ran","ram","ran"],
       ["苇筒","t a l a","tsala","tsala","tsala"],
       ["浅窝","m a r a","mara","nara","mara"]],
     ask:[
       ["渡钱","t o m","tson","tsom","tson"],
       ["木盘","p o m","pon","pom","pon"],
       ["岸鸟","t i r","tsir","tsir","tsir"]],
     seal:[
       ["舟肋","t a k a m","tsakan",["tsakam","takan","tsakan"]],
       ["苇垫","l u m","lun",["lum","lun","nun"]]],
     ending:"渡簿的空页留下两种写法。一个变化改词首 t，一个改词尾 m；任一排列都给出相同末读。"}
  ];
  function step(input, rule) {
    const [,from,to,left,right] = rule;
    return input.map((token, i) => token === from &&
      (!left || left === (input[i-1] ?? "#")) &&
      (!right || right === (input[i+1] ?? "#")) ? to : token);
  }
  function trace(word, chain) {
    const stages = [word.split(" ")];
    for (const id of chain) stages.push(step(stages.at(-1), rules[id]));
    return stages;
  }
  function read(word, chain) { return trace(word,chain).at(-1).join(""); }
  // Compare only player-selected cards and the three published inquiry roots.
  // No modern observation or sealed record is consulted by this calculation.
  function compareProbes(c, chain) {
    const reversed = [...chain].reverse();
    return c.ask.map(([gloss, root]) => {
      const paths = [chain, reversed].map(order => trace(root, order).map(stage => stage.join("")));
      return {gloss, root, paths, splits: paths[0][2] !== paths[1][2]};
    });
  }
  function hypotheses(c, records) {
    return c.cards.flatMap(a => c.cards.filter(b => a !== b).map(b => [a,b]))
      .filter(chain => records.every(row => read(row[1],chain) === row[c.target+2]));
  }
  return {rules,ports,cases,step,trace,read,hypotheses,compareProbes};
})();
if (typeof module !== "undefined") module.exports = Ferry;
