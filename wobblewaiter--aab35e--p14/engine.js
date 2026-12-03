/* One change of hands, then one tick of every occupied spindle. */
"use strict";
const Supper = (() => {
  const motifs = {
    star: ["✦", "星花", "#ffc76c"], moon: ["☾", "月牙", "#ffe9ad"],
    fan: ["◇", "折扇", "#99d6c8"], plum: ["✿", "梅花", "#ff9f92"],
    wave: ["≈", "水纹", "#99cce4"]
  };
  const band = {
    brass: ["小号手 灯枝", "我把最后一个长音吹成了热气。", "灯枝摸了摸凉下来的号口。"],
    drum: ["鼓手 桃核", "桃核把两根鼓槌插进了围裙。", "桃核敲了两下空碗。"],
    bass: ["贝斯手 鱼骨", "鱼骨压住尾音，给阿杳让出半张凳。", "鱼骨把空凳收进了琴盒旁。"]
  };
  // plate = [motif, initial speed, decay, grace, initial lean]
  // order = [motif, musician, station, first rest beat, last rest beat]
  const acts = [
    {name:"旗子举起来", part:"开场", dish:"桂花酥 / 盐梅饼", lead:"三角旗一举，灯枝便会放下小号。先照看脚边的星花，再去最右边撤月牙盘。",
     limit:24, start:0, plates:[["star",3,1,4,1],["fan",26,1,4,0],["moon",23,2,4,0]],
     orders:[["moon","brass",2,7,8],["fan","drum",0,13,15]]},
    {name:"漏勺打切分", part:"报菜", dish:"姜糖卷 / 鸭油酥", lead:"鱼骨在最左边空出琴弦。月牙盘已在减速，先向右一步撤盘，再折返送到鱼骨手中。",
     limit:26,start:1,plates:[["star",29,1,3,0],["plum",25,1,4,0],["moon",4,2,5,0],["wave",32,1,4,0]],
     orders:[["moon","bass",0,8,10],["wave","drum",3,16,18]]},
    {name:"有人喊再来一盘", part:"返场", dish:"芋泥糕 / 胡椒桃", lead:"你站在右侧。鱼骨向水纹盘点头；送完后留意脚下的月牙伴舞盘，再绕到对面取星花。",
     limit:26,start:3,plates:[["star",29,1,5,0],["moon",10,1,5,0],["wave",4,1,4,0],["fan",27,1,4,0]],
     orders:[["wave","bass",1,7,9],["star","brass",3,16,20]]},
    {name:"三份点心，收灯", part:"谢幕", dish:"莲蓉角 / 栗子羹 / 桃酥", lead:"三个人依次停奏，月牙先给鼓手，水纹给小号，最后把星花送到舞台中央。",
     limit:30,start:2,plates:[["star",35,1,4,0],["moon",18,2,4,0],["plum",3,1,4,1],["wave",37,2,4,0],["fan",17,1,4,0]],
     orders:[["moon","drum",0,8,10],["wave","brass",4,16,18],["star","bass",2,24,27]]}
  ];
  const actions = ["L","R","F","T","S","W"];
  const labels = {L:"左移",R:"右移",F:"扶杆",T:"撤盘",S:"端送",W:"候拍"};
  function start(actIndex=0) {
    const act=acts[actIndex];
    return {act:actIndex,beat:0,pos:act.start,held:null,plates:act.plates.map(([id,speed,decay,grace,lean])=>
      ({id,speed,decay,grace,lean,where:"rod",caught:false,braced:false})),
      ended:false,log:[],line:act.lead};
  }
  function score(s) {
    return s.plates.reduce((sum,p)=>sum+(p.where==="fed"?30:p.where==="broken"?-9:p.where==="rod"?5:0)+(p.caught?16:0),0);
  }
  function reason(s,a) {
    if(s.ended) return "本幕已经收灯。";
    if(!actions.includes(a)) return "请从台口指令中选一项。";
    const act=acts[s.act], plate=s.plates[s.pos];
    if(a==="L" && s.pos===0 || a==="R" && s.pos===s.plates.length-1) return "已经到了舞台边沿。";
    if(a==="F"||a==="T"){
      if(s.held) return "双手端着盘，只能走位、候拍或端送。";
      if(plate.where!=="rod") return "这根杆上已经没有盘。";
      if(a==="T"&&!act.orders.some(o=>o[0]===plate.id)) return "这个花盘要留在台上伴舞。";
    }
    if(a==="S"){
      if(!s.held) return "请先在点心盘脚下撤盘。";
      const [,who,pos,first,last]=act.orders.find(o=>o[0]===s.held);
      if(s.pos!==pos) return band[who][0]+"在 "+station(pos)+"。";
      if(s.beat+1<first) return "乐手还在演奏，请候拍到第 "+first+" 拍。";
      if(s.beat+1>last) return "这段休止已经过去。";
    }
    return "";
  }
  function station(pos){return "台位 "+(pos+1);}
  function step(s,a){
    const error=reason(s,a);
    if(error) return {state:s,ok:false,message:error};
    const act=acts[s.act];
    const n={...s,plates:s.plates.map(p=>({...p})),log:s.log.concat(a),beat:s.beat+1};
    const here=n.plates[n.pos], events=[];
    if(a==="L"||a==="R"){n.pos+=a==="L"?-1:1;events.push("阿杳"+labels[a]+"至"+station(n.pos)+"。");}
    if(a==="W") events.push("阿杳听了一个空拍。");
    if(a==="F"){
      if(here.lean && !here.braced){here.braced=true;events.push("托住盘沿！下一拍再扶一次才能回正。");}
      else{
        if(here.lean>=here.grace-1 && !here.caught){here.caught=true;events.push("险救！观众笑成一片，喝彩 +16。");}
        else events.push("盘杆回正，盘沿又唱响了。");
        here.speed=Math.max(here.speed,30);here.lean=0;here.braced=false;
      }
    }
    if(a==="T"){n.held=here.id;here.where="hand";events.push("双手托起"+motifs[here.id][1]+"盘。");}
    if(a==="S"){
      const held=n.plates.find(p=>p.id===n.held);
      held.where="fed";n.held=null;
      const order=act.orders.find(o=>o[0]===held.id);
      events.push(band[order[1]][1]+" 送达 +30。");
    }
    for(let i=0;i<n.plates.length;i++){
      const p=n.plates[i];if(p.where!=="rod")continue;
      p.speed=Math.max(0,p.speed-p.decay);
      if(a==="F"&&i===s.pos)continue;
      p.braced=false;
      if(p.speed<=2||p.lean>0)p.lean++;
      if(p.lean>=p.grace){p.where="broken";events.push(motifs[p.id][1]+"盘滑落，台下响起一声「哎哟」。");}
    }
    const allFed=act.orders.every(([id])=>n.plates.find(p=>p.id===id).where==="fed");
    n.ended=allFed||n.beat>=act.limit;
    n.line=events.join(" ");
    return {ok:true,state:n,message:n.line};
  }
  function curtain(s){
    const act=acts[s.act];
    const served=act.orders.filter(([id])=>s.plates.find(p=>p.id===id).where==="fed").length;
    const broken=s.plates.filter(p=>p.where==="broken").length;
    const cheers=s.plates.filter(p=>p.caught).length;
    let title="散场的空椅";
    if(served>0)title="留了一盏灯";
    if(served===act.orders.length)title=broken?"碎瓷上的尾音":cheers?"全桌笑弯了腰":"安稳的夜宵";
    return {title,served,broken,cheers,score:score(s),reactions:act.orders.map(([id,who])=>{
      const p=s.plates.find(p=>p.id===id);
      return [band[who][0],motifs[id][0]+" "+motifs[id][1],p.where==="fed"?"吃到了":p.where==="broken"?"盘已碎":p.where==="hand"?"仍在手中":"留在杆上",p.where==="fed"?band[who][1]:band[who][2]];
    })};
  }
  function play(index,sequence){
    let s=start(index);
    for(const a of sequence){const result=step(s,a);if(!result.ok) throw Error("第 "+(s.beat+1)+" 拍 "+a+" · "+result.message);s=result.state;}
    return s;
  }
  return {motifs,band,acts,actions,labels,start,step,reason,station,score,curtain,play};
})();
if(typeof module!=="undefined"&&module.exports) module.exports=Supper;
