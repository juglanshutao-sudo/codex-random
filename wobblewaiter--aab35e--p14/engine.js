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
  const actions = ["L","R","F","T","S","W","C"];
  const labels = {L:"左移",R:"右移",F:"扶杆",T:"撤盘",S:"端送",W:"候拍",C:"提前谢幕"};
  function start(actIndex=0) {
    const act=acts[actIndex];
    return {act:actIndex,beat:0,pos:act.start,held:null,plates:act.plates.map(([id,speed,decay,grace,lean])=>
      ({id,speed,decay,grace,lean,where:"rod",caught:false,braced:false})),
      ended:false,log:[],line:act.lead};
  }
  function score(s) {
    return s.plates.reduce((sum,p)=>sum+(p.where==="fed"?30:p.where==="broken"?-9:p.where==="rod"?5:0)+(p.caught?16:0),0);
  }
  function orderState(s,order) {
    const [id,,seat,first,last]=order, rod=s.plates.findIndex(p=>p.id===id), p=s.plates[rod];
    const stop=reason=>({available:false,reason});
    if(p.where==="fed")return stop("已送达");
    if(p.where==="broken")return stop("盘已碎");
    if(p.where==="returned")return stop("已退盘，乐手失单");
    if(s.beat>=last)return stop("已错过休止");
    if(s.ended)return stop("本幕已收灯");
    if(s.held&&s.held!==id)return stop("先处理手中盘");
    const walks=p.where==="hand"?0:Math.abs(s.pos-rod);
    const earliest=s.beat+(p.where==="hand"?Math.abs(s.pos-seat):walks+1+Math.abs(rod-seat))+1;
    if(earliest>last)return stop("走位已赶不上休止");
    // Moves tick the spindle before the waiter can take its plate.
    if(p.where==="rod"){
      const untilLean=p.lean?1:Math.max(1,Math.ceil((p.speed-2)/p.decay));
      const untilBroken=untilLean+p.grace-p.lean-1;
      if(walks>=untilBroken)return stop("抵达盘杆前即会碎");
    }
    const arrival=Math.max(first,earliest);
    return {available:true,earliest:arrival,reason:arrival===s.beat+1?"此拍可端送":"最早第 "+arrival+" 拍可送"};
  }
  function heldLost(s){
    return Boolean(s.held&&!orderState(s,acts[s.act].orders.find(o=>o[0]===s.held)).available);
  }
  function reason(s,a) {
    if(s.ended) return "本幕已经收灯。";
    if(!actions.includes(a)) return "请从台口指令中选一项。";
    const act=acts[s.act], plate=s.plates[s.pos];
    if(a==="C" && (s.held||act.orders.some(o=>orderState(s,o).available))) return "还有点心或手中盘需要处理。";
    if(a==="L" && s.pos===0 || a==="R" && s.pos===s.plates.length-1) return "已经到了舞台边沿。";
    if(a==="F"||a==="T"){
      if(s.held){
        if(a==="T"&&heldLost(s))return "";
        return heldLost(s)?"手中盘已经失单，按 T 退盘可腾出双手。":"双手端着盘，只能走位、候拍或端送。";
      }
      if(plate.where!=="rod") return "这根杆上已经没有盘。";
      if(a==="T"){
        const order=act.orders.find(o=>o[0]===plate.id);
        if(!order)return "这个花盘要留在台上伴舞。";
      }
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
    if(a==="C") events.push("剩余点心已经无法送到，阿杳向乐队鞠躬收灯。");
    if(a==="W") events.push("阿杳听了一个空拍。");
    if(a==="F"){
      if(here.lean && !here.braced){here.braced=true;events.push("托住盘沿！下一拍再扶一次才能回正。");}
      else{
        if(here.lean>=here.grace-1 && !here.caught){here.caught=true;events.push("险救！观众笑成一片，喝彩 +16。");}
        else events.push("盘杆回正，盘沿又唱响了。");
        here.speed=Math.max(here.speed,30);here.lean=0;here.braced=false;
      }
    }
    if(a==="T"){
      if(n.held){
        const plate=n.plates.find(p=>p.id===n.held);
        plate.where="returned";n.held=null;
        events.push(motifs[plate.id][1]+"错过休止，已退到台后。耗去一拍，本单失去 30 分送达机会。");
      }else{n.held=here.id;here.where="hand";events.push("双手托起"+motifs[here.id][1]+"盘。");}
    }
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
    n.ended=a==="C"||allFed||n.beat>=act.limit;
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
      return [band[who][0],motifs[id][0]+" "+motifs[id][1],p.where==="fed"?"吃到了":p.where==="broken"?"盘已碎":p.where==="hand"?"仍在手中":p.where==="returned"?"失单已退盘":"留在杆上",p.where==="fed"?band[who][1]:band[who][2]];
    })};
  }
  function play(index,sequence){
    let s=start(index);
    for(const a of sequence){const result=step(s,a);if(!result.ok) throw Error("第 "+(s.beat+1)+" 拍 "+a+" · "+result.message);s=result.state;}
    return s;
  }
  function compareTakes(act,original,changed){
    const first=play(act,original),second=play(act,changed);
    if(!first.ended||!second.ended)throw Error("对照需要两份完整走位");
    let shared=0;
    while(shared<original.length&&shared<changed.length&&original[shared]===changed[shared])shared++;
    const same=original.length===shared&&changed.length===shared;
    const disposition={fed:"送达",broken:"盘碎",returned:"退盘失单",rod:"留在杆上",hand:"留在手中"};
    function summarize(s){
      const c=curtain(s);
      return {score:c.score,served:c.served,missed:acts[act].orders.length-c.served,cheers:c.cheers,broken:c.broken,
        dishes:acts[act].orders.map(([id])=>motifs[id][1]+" "+disposition[s.plates.find(p=>p.id===id).where]),
        saves:s.plates.filter(p=>p.caught).map(p=>motifs[p.id][1]),beat:s.beat};
    }
    function actionName(seq){
      if(!seq[shared])return "已经谢幕";
      const before=play(act,seq.slice(0,shared));
      return seq[shared]==="T"&&heldLost(before)?"退盘":labels[seq[shared]];
    }
    return {divergence:same?null:shared+1,moves:same?[]:[actionName(original),actionName(changed)],original:summarize(first),changed:summarize(second)};
  }
  return {motifs,band,acts,actions,labels,start,step,reason,station,score,curtain,play,orderState,heldLost,compareTakes};
})();
if(typeof module!=="undefined"&&module.exports) module.exports=Supper;
