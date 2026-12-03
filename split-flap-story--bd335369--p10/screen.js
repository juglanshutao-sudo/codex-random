const score = compileStory(story);
const $ = selector => document.querySelector(selector);
const pad = n => String(n).padStart(2, "0");
let frame = 0, timer = null, lastMark = -1;
const flaps = Array.from({length: 6}, () => {
  const el = document.createElement("div");
  el.className = "flap"; el.setAttribute("aria-hidden", "true");
  el.append(document.createElement("span"));
  for (const cls of ["oldbottom", "oldtop", "newbottom"]) {
    const half = document.createElement("span");
    half.className = "leaf " + cls;
    el.append(half);
  }
  $("#board").append(el);
  return el;
});
$("#scrub").max = score.frames.length - 1;
$("#total").textContent = pad(score.frames.length);
function render(animate = false) {
  const f = score.frames[frame];
  flaps.forEach((el, i) => {
    if (!animate) el.classList.remove("change");
    const value = f.word[i];
    const glyph = el.firstElementChild;
    if (glyph.textContent !== value) {
      el.classList.remove("change");
      for (const half of el.querySelectorAll(".leaf"))
        half.dataset.character = half.classList.contains("newbottom") ? value : glyph.textContent;
      glyph.textContent = value;
      if (animate) { void el.offsetWidth; el.classList.add("change"); }
    }
  });
  $("#board").setAttribute("aria-label", "字板 " + f.word);
  $("#num").textContent = pad(frame + 1);
  $("#scrub").value = frame;
  $("#scrub").setAttribute("aria-valuetext", "第 " + (frame+1) + " 帧，" + f.word);
  const seen = score.stops.findLastIndex(s => s.first <= frame);
  const returning = f.phase === "return";
  const mark = returning ? -2 : seen;
  const stop = score.stops[seen];
  $("#cuekind").textContent = returning ? "回程 · 字轮向前复位" : ["起报 · 原停靠站","票背留言 · 第一行","票背留言 · 第二行","票背留言 · 第三行","落款 · 临时停靠站"][seen];
  $("#gloss").textContent = returning ? "回到桥头" : stop.gloss;
  $("#note").textContent = returning ? "人已下了站台。空荡的候车室里，六只字轮继续向前，把桥头的名字转回来。" : stop.note;
  if (mark !== lastMark) { $("#announce").textContent = returning ? "正向机械复位" : stop.word + "，" + stop.gloss; lastMark = mark; }
  $("#play").textContent = timer ? "Ⅱ 暂停" : frame >= score.arrivalFrame ? "↻ 播放复位" : frame ? "▶ 继续播放" : "▶ 播放改站";
}
function halt() { if (timer !== null) clearInterval(timer); timer = null; }
function forward() { frame = (frame + 1) % score.frames.length; }
$("#play").addEventListener("click", () => {
  if (timer) halt();
  else {
    const reset = frame >= score.arrivalFrame;
    timer = setInterval(() => {
      forward();
      if ((!reset && frame === score.arrivalFrame) || (reset && frame === 0)) halt();
      render(true);
    }, story.tickMs);
  }
  render();
});
$("#next").addEventListener("click", () => { halt(); forward(); render(true); });
$("#scrub").addEventListener("input", e => { halt(); frame = Number(e.target.value); render(); });
document.addEventListener("visibilitychange", () => { if (document.hidden) {halt(); render();} });
const physical = score.frames[0].pos.slice();
story.rings.forEach((_, i) => $("#wheel").add(new Option("第 " + (i+1) + " 列", i)));
function bench() {
  const j = Number($("#wheel").value), ring = story.rings[j], pos = physical[j];
  $("#strip").replaceChildren(...Array.from(ring, (value, i) => {
    const cell = document.createElement("span");
    cell.className = "tooth" + (pos === i ? " active" : "");
    cell.textContent = value === " " ? "␣" : value;
    return cell;
  }));
  $("#benchread").textContent = "齿位 " + pad(pos+1) + " / " + pad(ring.length) + "　·　当前 " + (ring[pos].trim() || "空格") + "　·　下一齿 " + (ring[(pos+1)%ring.length].trim() || "空格");
}
$("#wheel").addEventListener("change", bench);
$("#jog").addEventListener("click", () => {
  const j = Number($("#wheel").value);
  physical[j] = (physical[j] + 1) % story.rings[j].length;
  bench();
});
render(); bench();
