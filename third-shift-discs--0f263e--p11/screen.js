"use strict";
const byId = (id) => document.getElementById(id);
const chapters = [...document.querySelectorAll("[data-c]")];
const frames = [];
const state = { chapter: 0, position: 0, playing: false, lastTime: null, rate: 6, frame: -1 };

function rotateWheel() {
  byId("rotor").setAttribute("transform", "rotate(" + state.position * 30 + ")");
  const sampled = Math.floor(state.position) % 12;
  if (sampled === state.frame) return;
  state.frame = sampled;
  // Invert the printed tile's scale and mirror. Expose the entire
  // physical disc at the last exact crossing of the stationary top gate.
  byId("exposure").setAttribute("transform",
    "translate(80 74) scale(" + (-1/.165) + " " + (1/.165) + ") translate(0 65) rotate(" + (sampled*30) + ")");
  const beat = PLATES.beats[state.chapter][sampled];
  byId("beat").textContent = beat;
  byId("pose-title").textContent = PLATES.names[state.chapter] + ", " + beat;
  byId("counter").textContent = "FRAME " + String(sampled+1).padStart(2,"0") + " / 12";
  frames.forEach((button,i) => button.setAttribute("aria-pressed", String(i === sampled)));
}

function setPlay(on) {
  state.playing = on;
  state.lastTime = null;
  byId("play").innerHTML = on ? '<span aria-hidden="true" class="pause-icon"></span> Pause loop' : '<span aria-hidden="true" class="play-icon"></span> Play loop';
  byId("play").setAttribute("aria-pressed", String(on));
  if (!on) { state.position = Math.floor(state.position); rotateWheel(); }
}

function selectChapter(index) {
  if (state.playing) setPlay(false);
  state.chapter = index;
  state.position = 0;
  state.frame = -1;
  byId("geometry").innerHTML = PLATES.wheels[index];
  byId("print-sheet").src = "editions/plate-" + (index+1) + ".svg";
  byId("print").textContent = "Print disc " + PLATES.roman[index];
  byId("name").textContent = PLATES.names[index];
  byId("translation").textContent = PLATES.cn[index];
  byId("plate-label").textContent = "PLATE " + PLATES.roman[index] + "  /  " + PLATES.routes[index].toUpperCase();
  chapters.forEach((button,i) => button.setAttribute("aria-pressed", String(i === index)));
  rotateWheel();
}

function selectFrame(index) {
  setPlay(false);
  state.position = (index + 12) % 12;
  rotateWheel();
}

for (let i=0; i<12; i++) {
  const button = document.createElement("button");
  button.textContent = String(i+1).padStart(2,"0");
  button.setAttribute("aria-label", "Frame " + (i+1));
  button.onclick = () => selectFrame(i);
  frames.push(button);
  byId("frames").append(button);
}
chapters.forEach((button,i) => button.onclick = () => selectChapter(i));
byId("play").onclick = () => setPlay(!state.playing);
byId("back").onclick = () => selectFrame(state.frame-1);
byId("forward").onclick = () => selectFrame(state.frame+1);
byId("speed").onchange = event => { state.rate = Number(event.target.value); };
document.addEventListener("keydown", event => {
  if (event.altKey || event.ctrlKey || event.metaKey || event.target.matches("input,select,textarea")) return;
  if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
    event.preventDefault();
    selectFrame(state.frame + (event.key === "ArrowRight" ? 1 : -1));
  } else if (/^[1-3]$/.test(event.key)) {
    selectChapter(Number(event.key)-1);
  } else if (event.code === "Space" && !event.target.closest("button,a")) {
    event.preventDefault();
    setPlay(!state.playing);
  }
});
byId("print").onclick = async () => {
  setPlay(false);
  await byId("print-sheet").decode();
  window.print();
};
document.addEventListener("visibilitychange",()=> { if(document.hidden) setPlay(false); });
function tick(time) {
  if (state.playing) {
    if (state.lastTime !== null) state.position = (state.position + (time-state.lastTime)/1000*state.rate) % 12;
    state.lastTime = time;
    rotateWheel();
  }
  requestAnimationFrame(tick);
}
selectChapter(0);
setPlay(false);
requestAnimationFrame(tick);
