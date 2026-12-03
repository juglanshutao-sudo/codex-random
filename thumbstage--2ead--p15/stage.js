"use strict";
const byId = id => document.getElementById(id);
const pad = n => String(n).padStart(2, "0");
const tracks = [
  {grip: "上握点", name: "水脊", act: "ACT I", synopsis: "一滴水离开旧管口，借着池底的坡度，卷起它唯一的一道浪。"},
  {grip: "中握点", name: "队列", act: "ACT II", synopsis: "三只朱鹭横穿干涸的泳道。领头的停步时，队尾终于赶上。"},
  {grip: "下握点", name: "月光", act: "ACT III", synopsis: "月亮沿扶梯沉进泳池，悄悄把自己放进排水口。"}
];
const openings = heightAtGrip.map((_, i) => readOpenings(leaves,i).map(opening=>opening.exposed));
let grip = 0, step = 0, timer = null;
const buttons = [...document.querySelectorAll("[data-grip]")];
function update() {
  const track = tracks[grip];
  const frame = openings[grip][step];
  byId("gripName").textContent = track.grip;
  byId("actNo").textContent = track.act;
  byId("sceneName").textContent = track.name;
  byId("synopsis").textContent = track.synopsis;
  byId("folioTrack").textContent = track.name;
  byId("leafNo").textContent = "LEAF " + pad(frame.number);
  byId("plate").src = "plates/" + pad(frame.number) + ".svg";
  byId("plate").alt = frame.description;
  byId("progress").textContent = pad(step + 1) + " / " + pad(openings[grip].length);
  byId("prev").disabled = step === 0;
  byId("next").disabled = step === openings[grip].length - 1;
  byId("playIcon").textContent = timer ? "Ⅱ" : "▶";
  byId("playText").textContent = timer ? "暂停表演" : step === 7 ? "重放本场" : step ? "继续松页" : "松页表演";
  byId("status").textContent = track.name + "，第 " + (step + 1) + " 幕。" + frame.description;
  buttons.forEach((button, i) => button.setAttribute("aria-pressed", String(i === grip)));
  [...byId("strip").children].forEach((button,i) => button.setAttribute("aria-pressed",String(i===step)));
}
function stop() { clearInterval(timer); timer = null; }
function selectStep(value) {
  stop(); step = Math.max(0, Math.min(value, openings[grip].length - 1)); update();
}
function selectGrip(i) {
  stop(); grip = i; step = 0;
  const cards = openings[grip].map((frame,j) => {
    const button = document.createElement("button");
    button.setAttribute("aria-label", "第 " + (j+1) + " 幕。" + frame.description);
    const img = new Image(); img.src = "plates/" + pad(frame.number) + ".svg"; img.alt = "";
    const label = document.createElement("span"); label.textContent = pad(j+1);
    button.append(img,label); button.onclick = () => selectStep(j);
    return button;
  });
  byId("strip").replaceChildren(...cards); update();
}
byId("play").onclick = () => {
  if (timer) { stop(); update(); return; }
  if (step === openings[grip].length - 1) step = 0;
  timer = setInterval(() => {
    step++;
    if (step === openings[grip].length - 1) stop();
    update();
  }, 580);
  update();
};
byId("prev").onclick = () => selectStep(step-1);
byId("next").onclick = () => selectStep(step+1);
buttons.forEach((button,i) => button.onclick = () => selectGrip(i));
document.addEventListener("visibilitychange", () => { if (document.hidden && timer) {stop();update();} });
document.querySelector('a[href="#binding"]').onclick = () => {byId("binding").open = true;};
if (location.hash === "#binding") byId("binding").open = true;
openings.forEach((frames,i) => {
  const row = byId("bindingRows").insertRow();
  [tracks[i].grip,frames.map(f=>pad(f.number-1)).join(" "),frames.map(f=>pad(f.number)).join(" ")].forEach(value => {row.insertCell().textContent = value;});
});
selectGrip(0);

// Centers follow the drawn subject so a phone reader can inspect the original vector strokes.
const centers=[
  [[122,227],[122,236],[133,251],[174,254],[191,252],[242,249],[299,274],[384,297]],
  [[65,282],[85,286],[124,278],[175,268],[220,265],[258,260],[287,255],[320,256]],
  [[538,59],[538,77],[539,109],[545,142],[548,173],[514,220],[451,263],[383,295]]
];
byId("loupe").onclick=()=>{
  stop(); update();
  const frame=openings[grip][step], [cx,cy]=centers[grip][step];
  const w=grip===1?225:245, h=w*7/12;
  const x=Math.max(0,Math.min(720-w,cx-w/2)), y=Math.max(0,Math.min(420-h,cy-h/2));
  byId("crop").setAttribute("viewBox",[x,y,w,h].join(" "));
  byId("crop").setAttribute("aria-label",frame.description);
  byId("cropImage").setAttribute("href","plates/"+pad(frame.number)+".svg");
  byId("detailTitle").textContent=tracks[grip].name+" · 第 "+(step+1)+" 幕";
  byId("detailAlt").textContent=frame.description;
  byId("detail").showModal();
};
byId("closeDetail").onclick=()=>byId("detail").close();
