"use strict";
const element = id => document.getElementById(id);
const two = value => String(value).padStart(2,"0");
const names = ["上","中","下"];
const story = {water: "水脊", queue: "队列", moon: "月光", leader: "前导叶"};
const buttons = [...document.querySelectorAll("[data-choice]")];
// The last leaf of the seven-leaf proof gets the same flush edge as the full book's terminal.
const sample = leaves.slice(0,7).map((leaf,i) => i===6 ? {...leaf,polygon:leaves.at(-1).polygon} : leaf);
const sampleSwapped = [sample[0],sample[2],sample[1],...sample.slice(3)];
const stacks = {full: leaves, sample, swapped: sampleSwapped};
let stack = leaves, grip = 0, turn = 0, turns = [], shown = false;
function svgNode(tag,attrs,text) {
  const node=document.createElementNS("http://www.w3.org/2000/svg",tag);
  Object.entries(attrs).forEach(([key,value])=>node.setAttribute(key,value));
  if (text !== undefined) node.textContent=text;
  return node;
}
function card(leaf,role) {
  const card=document.createElement("div"); card.className="piece "+role;
  const svg=svgNode("svg",{viewBox:"-1 -2 100 65","aria-hidden":"true"});
  const held=role==="key", mystery=role==="unseen";
  // Hide the answer until the reader lifts the packet.
  if (mystery) {
    svg.append(svgNode("rect",{x:0,y:0,width:86,height:60,fill:"#e4e1cf",stroke:"#51695d","stroke-dasharray":"2 2"}));
    svg.append(svgNode("text",{x:42,y:35,"text-anchor":"middle","font-size":15,fill:"#51695d"},"?"));
  } else {
    svg.append(svgNode("polygon",{points:leaf.polygon.map(p=>p.join(",")).join(" "),fill:held?"#f3c4aa":"#f7f2df",stroke:"#284a44","stroke-width":.8}));
    svg.append(svgNode("path",{d:"M5 1v58",stroke:"#748176","stroke-width":.6,"stroke-dasharray":"2 1"}));
    if (role==="exposed" && leaf.number && stack!==leaves) {
      svg.append(svgNode("image",{href:"sample-faces/"+two(leaf.number)+".svg",x:0,y:0,width:94,height:60}));
    } else if (role==="exposed" && leaf.number) {
      svg.append(svgNode("image",{href:"plates/"+two(leaf.number)+".svg",x:9,y:6,width:73,height:44}));
      svg.append(svgNode("text",{x:9,y:57,"font-size":4.5,fill:"#173c3d"},"LEAF "+two(leaf.number)));
    } else {
      svg.append(svgNode("text",{x:40,y:35,"text-anchor":"middle","font-size":18,fill:"#173c3d"},two(leaf.number)));
      const y=heightAtGrip[grip];
      svg.append(svgNode("path",{d:"M77 "+y+"h20",stroke:"#993c28","stroke-width":.8,"stroke-dasharray":"1.5 1"}));
      svg.append(svgNode("circle",{cx:90,cy:y,r:2,stroke:"#993c28",fill:held?"#a6442d":"#dce2d3"}));
    }
  }
  const label=document.createElement("p");
  const labels={short:"裁短，随前叠带起",key:"凸台碰到手指",unseen:"待揭开的右侧正面",exposed:"露出"+(story[leaf.track]||"")+" · 第 "+leaf.frame+" 幕"};
  label.textContent=(mystery?"":"叶 "+two(leaf.number)+" · ")+labels[role];
  card.append(svg,label);return card;
}
function action(label,fn,className) {
  const b=document.createElement("button"); b.textContent=label;b.onclick=fn;if(className)b.className=className;return b;
}
function redraw(prediction) {
  const open=turns[turn], packet=open.packet, key=two(open.key.number), visible=two(open.exposed.number);
  buttons.forEach((b,i)=>b.setAttribute("aria-pressed",String(i===grip)));
  element("round").textContent="第 "+(turn+1)+" / "+turns.length+" 轮";
  element("heading").textContent=shown?"抬过的叶叠与露出的右页":"手指碰到哪一叶？";
  const packetName = packet.length===1 ? "叶 "+key : "叶 "+packet.map(l=>two(l.number)).join("、");
  element("hint").textContent=names[grip]+"档距顶边 "+heightAtGrip[grip]+" mm。红色圆点标出指腹；各叶从左到右依次叠在前后。";
  element("packet").replaceChildren(...packet.map(l=>card(l,l===open.key?"key":"short")),card(open.exposed,shown?"exposed":"unseen"));
  const box=element("answers");
  const swapped = element("mode").value === "swapped";
  element("repair").hidden=!(swapped && shown);
  if (swapped && shown) {
    const correct=readOpenings(sample,grip)[turn].exposed;
    element("diagnosis").textContent=open.exposed.number===correct.number
      ? "本轮碰巧露出正确的 "+two(correct.number)+"。重查第一轮，01 与 02 在叠序中互换。"
      : "装订检查：本应露出 "+two(correct.number)+"（"+story[correct.track]+"），实见 "+visible+"（"+story[open.exposed.track]+"）。交换 01 与 02，再从前导叶试一次。";
  }
  if (!shown) {
    element("prompt").textContent="抬起"+packetName+"后，右侧露出哪张正面？";
    element("feedback").textContent="";
    const order=turn%2?[open.exposed,open.key]:[open.key,open.exposed];
    box.replaceChildren(...order.map(l=>action("叶 "+two(l.number),()=>{shown=true;redraw(l.number);box.firstChild.focus({preventScroll:true});})));
  } else {
    const ok=prediction===open.exposed.number;
    element("prompt").textContent="抬起 "+key+" 的凸台，露出 "+visible+" 的正面。";
    element("feedback").textContent=(ok?"猜对了。":"你选的是刚刚抬过的叶。")+"本轮向左带起"+packetName+"，右手边现在是叶 "+visible+"。";
    const end=turn===turns.length-1;
    box.replaceChildren(action(end?"从前导叶重来":"继续下一叠",()=>{turn=end?0:turn+1;shown=false;redraw();box.firstChild.focus({preventScroll:true});},"next"));
  }
}
function reset(i) {grip=i;turn=0;shown=false;turns=readOpenings(stack,i);redraw();}
buttons.forEach((b,i)=>b.onclick=()=>reset(i));
function changeStack(mode) {
  element("mode").value=mode; stack=stacks[mode]; reset(grip);
}
element("mode").onchange=e=>changeStack(e.target.value);
element("restore").onclick=()=>{changeStack("sample");element("answers").firstChild.focus({preventScroll:true});};
const requestedMode = new URLSearchParams(location.search).get("mode");
changeStack(Object.hasOwn(stacks,requestedMode)?requestedMode:"full");
