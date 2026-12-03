"use strict";
const Night = (() => {
  const books = [
    {name:"城的表面", theme:"城市", words:["灯影","铆钉","栏杆","水纹","窗框","桥墩","门缝","路牌"], note:"由水面的光，走到返家的路牌。"},
    {name:"身体内侧", theme:"身体", words:["指节","手背","掌纹","衣袖","眼睑","呼吸","肩窝"], note:"从手指走向肺，再回到相靠的肩。"},
    {name:"记忆背面", theme:"记忆", words:["旧址","乳名","门牌","笔迹","邮戳","回音","折痕","旧历","口信"], note:"循着旧地址，走回尚未捎到的口信。"}
  ];
  const poems = [
    {title:"把雨带上桥",time:"23:41",place:"武昌 · 桥头",lines:[
      ["雨跟着最后一个人上车。"],
      ["我在起雾的玻璃上描出",0,"，"],
      ["用袖口轻轻擦去",3,"。"],
      ["到了桥头，",0,"还在，"],
      ["像有人把回程也买了票。"]]},
    {title:"江心换座",time:"23:49",place:"长江 · 桥中",lines:[
      ["江走它的，车走它的。"],
      ["每逢换挡，",1,"便轻轻一颤。"],
      ["她把空座让给",5,"，"],
      ["自己站着，听",2,"往后退。"],
      ["一声轮响，把两岸缝在一起。"]]},
    {title:"末站没有雨",time:"23:56",place:"汉阳 · 桥下",lines:[
      ["下桥时，雨留在了另一岸。"],
      ["车灯把",7,"送到巷口，"],
      ["我的口袋里还压着",4,"。"],
      ["母亲问一路怎样。我说，",6,"，"],
      ["说完才发觉，那是上一站的名字。"]]}
  ];
  const mod=(n,k)=>((n%k)+k)%k;
  const signed=n=>n>0?"+"+n:String(n);
  const limit=4096;
  function fresh(){
    return {station:0, pages:poems.map(p=>({book:0,shift:0,lines:p.lines.map(()=>0),pins:{}}))};
  }
  function key(line,column){return line+"."+column;}
  function trace(s,line,column){
    const page=s.pages[s.station], seed=poems[s.station].lines[line][column];
    const pin=page.pins[key(line,column)];
    const {book,step}=pin||{book:page.book,step:page.shift+page.lines[line]};
    const words=books[book].words, start=mod(seed,words.length), target=mod(start+step,words.length);
    return {seed,book,step,start,target,word:words[target],pinned:!!pin};
  }
  function bounded(x,lo,hi){return Number.isInteger(x)&&x>=lo&&x<=hi;}
  function apply(s,e){
    if(!Array.isArray(e)) throw Error("操作格式有误");
    const [op,a,b,chosenBook,step]=e, p=s.pages[s.station], lines=poems[s.station].lines;
    if(op==="station"&&e.length===2&&bounded(a,0,2)) s.station=a;
    else if(op==="book"&&e.length===2&&bounded(a,0,2)) p.book=a;
    else if(op==="whole"&&e.length===2&&bounded(a,-99,99)) p.shift=a;
    else if(op==="line"&&e.length===3&&bounded(a,0,lines.length-1)&&lines[a].some(Number.isInteger)&&bounded(b,-99,99)) p.lines[a]=b;
    else if(op==="pin"&&e.length===3&&bounded(a,0,lines.length-1)&&bounded(b,0,lines[a].length-1)&&Number.isInteger(lines[a][b])){
      const id=key(a,b);
      if(p.pins[id]) delete p.pins[id];
      else {const {book,step}=trace(s,a,b); p.pins[id]={book,step};}
    } else if(op==="take"&&e.length===5&&bounded(a,0,lines.length-1)&&bounded(b,0,lines[a].length-1)&&
      Number.isInteger(lines[a][b])&&bounded(chosenBook,0,books.length-1)&&bounded(step,-198,198)){
      p.pins[key(a,b)]={book:chosenBook,step};
    } else throw Error("不支持的操作或词位");
    return s;
  }
  function read(score){
    if(!score||!["night-dictionary/1","night-dictionary/2"].includes(score.format)||!Array.isArray(score.events)||score.events.length>limit) throw Error("谱件格式、版本或长度有误");
    if(score.format==="night-dictionary/1" && score.events.some(e=>Array.isArray(e)&&e[0]==="take")) throw Error("取词需要第二版诗谱");
    return score.events.reduce(apply,fresh());
  }
  const make=(events=[])=>({format:events.some(e=>Array.isArray(e)&&e[0]==="take")?"night-dictionary/2":"night-dictionary/1",events});
  const presets=[
    {name:"雨停在掌心",events:[["pin",3,1],["book",1],["whole",2]]},
    {name:"江声倒着走",events:[["station",1],["book",2],["whole",-2],["line",2,1]]},
    {name:"捎给旧地址",events:[["station",2],["book",2],["whole",1],["pin",1,1],["book",0],["line",3,-2]]}
  ];
  function text(s){return poems[s.station].lines.map((row,i)=>row.map((x,j)=>typeof x==="string"?x:trace(s,i,j).word).join(""));}
  return {books,poems,signed,limit,fresh,trace,apply,read,make,presets,text};
})();
if(typeof module!=="undefined")module.exports=Night;
