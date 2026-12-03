const stops = document.getElementById('stops');
const aperture = document.getElementById('window');
const wheel = document.getElementById('wheel');
const paper = document.querySelector('.paper');
const back = document.getElementById('back');
const forward = document.getElementById('forward');
const cueStep = 760;
const limit = cueStep * (SCORE.length - 1);
const numerals = '一二三四五';
let position = 0;
let current = -1;
const text = (id, value) => { document.getElementById(id).textContent = value; };
const stopButtons = SCORE.map((cue, index) => {
  const button = document.createElement('button');
  button.textContent = cue.name;
  button.setAttribute('aria-label', '对准第' + numerals[index] + '幕 ' + cue.name);
  button.addEventListener('click', () => moveTo(index * cueStep));
  stops.append(button);
  return button;
});
wheel.removeAttribute('aria-hidden');
wheel.setAttribute('role', 'slider');
wheel.tabIndex = 0;
wheel.setAttribute('aria-label', '摇柄，顺时针正摇，逆时针回摇');
wheel.setAttribute('aria-valuemin', '0');
wheel.setAttribute('aria-valuemax', String(limit));
function moveTo(target, source = "performer") {
  position = Math.min(limit, Math.max(0, target));
  if (source === "performer") window.dispatchEvent(new CustomEvent("ferry-move", {detail: position}));
  const index = Math.round(position / cueStep);
  const cue = SCORE[index];
  paper.style.transform = 'translateX(' + (-100 * position / (limit + 800)) + '%)';
  wheel.style.setProperty('--angle', (position / cueStep * 360) + 'deg');
  back.disabled = position === 0;
  forward.disabled = position === limit;
  for (const element of [aperture, wheel]) {
    element.setAttribute('aria-valuenow', String(Math.round(position)));
    element.setAttribute('aria-valuetext', cue.name + '，画带 ' + Math.round(position / limit * 100) + '%');
  }
  if (index === current) return;
  current = index;
  stopButtons.forEach((button, i) => button.setAttribute('aria-current', String(i === index)));
  text('cue-count', ('0' + (index + 1)) + ' / 05');
  text('stage-caption', '第' + numerals[index] + '幕 · ' + cue.name);
  text('act-title', cue.name);
  text('act-en', cue.en);
  for (const id of ['speaker', 'line', 'reply', 'answer', 'action']) text(id, cue[id]);
  aperture.setAttribute('aria-description', cue.image);
}
function keyMove(event) {
  const increment = event.shiftKey ? 76 : 12;
  const values = {ArrowRight: position + increment, ArrowLeft: position - increment, Home: 0, End: limit};
  if (!(event.key in values)) return;
  event.preventDefault();
  moveTo(values[event.key]);
}
aperture.addEventListener('keydown', keyMove);
wheel.addEventListener('keydown', keyMove);
function connectDrag(element, coordinate, advance) {
  let active = null;
  let previous = 0;
  element.addEventListener('pointerdown', e => {
    if (active !== null || e.button !== 0) return;
    active = e.pointerId;
    previous = coordinate(e);
    element.setPointerCapture(active);
  });
  element.addEventListener('pointermove', e => {
    if (active !== e.pointerId) return;
    const value = coordinate(e);
    const delta = advance(value - previous);
    previous = value;
    moveTo(position + delta);
  });
  element.addEventListener('lostpointercapture', () => { active = null; });
}
connectDrag(aperture, e => e.clientX, dx => -dx / aperture.clientWidth * 800);
connectDrag(wheel, e => {
  const box = wheel.getBoundingClientRect();
  return Math.atan2(e.clientY - box.top - box.height / 2, e.clientX - box.left - box.width / 2);
}, angle => Math.atan2(Math.sin(angle), Math.cos(angle)) / (2 * Math.PI) * cueStep);
function hold(button, direction) {
  let frame = 0;
  let last = 0;
  let started = 0;
  function release() {
    cancelAnimationFrame(frame);
    frame = 0;
  }
  function advance(now) {
    if (now - started > 220) {
      moveTo(position + direction * Math.min(45, now - last) * .43);
    }
    last = now;
    if (!button.disabled) frame = requestAnimationFrame(advance);
  }
  button.addEventListener('pointerdown', event => {
    if (event.button !== 0 || frame) return;
    button.setPointerCapture(event.pointerId);
    moveTo(position + direction * 28);
    started = last = performance.now();
    frame = requestAnimationFrame(advance);
  });
  button.addEventListener('click', event => {
    if (event.detail === 0) moveTo(position + direction * 28);
  });
  for (const name of ['pointerup', 'pointercancel', 'lostpointercapture']) button.addEventListener(name, release);
  window.addEventListener('blur', release);
  document.addEventListener('visibilitychange', () => { if (document.hidden) release(); });
}
hold(back, -1);
hold(forward, 1);
moveTo(0);
