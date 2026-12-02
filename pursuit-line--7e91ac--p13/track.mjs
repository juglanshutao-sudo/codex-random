import { rivalLap, laps } from './engine.mjs';
const c = document.querySelector('#track'),
  ctx = c.getContext('2d');
const X = 410,
  Y = 176,
  A = 188,
  R = 90,
  circumference = 4 * A + 2 * Math.PI * R;
const colors = {
  bg: '#102e31',
  seat: '#355453',
  plank: '#ddab77',
  stripe: '#966c49',
  rim: '#f1dfb6',
  ink: '#183735',
  own: '#dcf885',
  rival: '#ff927d',
};
function point(phase) {
  let d = (((phase % 1) + 1) % 1) * circumference;
  const arc = Math.PI * R;
  if (d < A) return [X + d, Y + R];
  d -= A;
  if (d < arc) {
    const a = Math.PI / 2 - d / R;
    return [X + A + R * Math.cos(a), Y + R * Math.sin(a)];
  }
  d -= arc;
  if (d < 2 * A) return [X + A - d, Y - R];
  d -= 2 * A;
  if (d < arc) {
    const a = -Math.PI / 2 - d / R;
    return [X - A + R * Math.cos(a), Y + R * Math.sin(a)];
  }
  return [X - A + d - arc, Y + R];
}
function oval(r, color, width) {
  ctx.beginPath();
  ctx.moveTo(X - A, Y - r);
  ctx.lineTo(X + A, Y - r);
  ctx.arc(X + A, Y, r, -Math.PI / 2, Math.PI / 2);
  ctx.lineTo(X - A, Y + r);
  ctx.arc(X - A, Y, r, Math.PI / 2, Math.PI * 1.5);
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();
}
function word(s, x, y, size, color, align = 'center', weight = 600) {
  ctx.font = weight + ' ' + size + 'px Arial, sans-serif';
  ctx.textAlign = align;
  ctx.fillStyle = color;
  ctx.fillText(s, x, y);
}
function station(fraction, count, color, square) {
  for (let i = count - 1; i >= 0; i--) {
    const [x, y] = point(fraction - i * 0.013);
    ctx.fillStyle = colors.ink;
    ctx.beginPath();
    ctx.arc(x + 1.5, y + 2, 6.8, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = colors.ink;
    ctx.lineWidth = 1.6;
    ctx.fillStyle = color;
    ctx.beginPath();
    if (square) ctx.rect(x - 5, y - 5, 10, 10);
    else ctx.arc(x, y, i === 0 ? 7 : 5.7, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }
}
function rivalPhase(s) {
  if (!s.lap) return 0.5;
  const difference = (s.third ?? s.head) - s.rival;
  // Relative displacement, in laps, at the time of the player's checkpoint.
  return 0.5 + difference / rivalLap(s.course, s.lap);
}
let raf = 0;
export function drawTrack(s, previous) {
  cancelAnimationFrame(raf);
  const motion =
    previous &&
    s.lap === previous.lap + 1 &&
    !matchMedia('(prefers-reduced-motion: reduce)').matches;
  const start = performance.now();
  function frame(now) {
    const t = motion ? Math.min(1, (now - start) / 850) : 1;
    ctx.fillStyle = colors.bg;
    ctx.fillRect(0, 0, c.width, c.height);
    ctx.save();
    ctx.translate(X, Y);
    ctx.rotate(-0.095);
    ctx.translate(-X, -Y);
    oval(152, colors.seat, 2);
    oval(147, colors.seat, 4);
    ctx.setLineDash([2, 5]);
    oval(141, '#71908a', 7);
    ctx.setLineDash([]);
    oval(R + 13, colors.rim, 55);
    oval(R + 13, colors.plank, 49);
    for (let i = -10; i < 38; i += 4) oval(R + i, colors.stripe, 0.8);
    oval(R - 8, '#447b85', 5);
    oval(R - 1, '#8f352a', 1.8);
    oval(R + 13, '#4b7682', 1.8);
    for (const sign of [-1, 1]) {
      ctx.fillStyle = colors.rim;
      ctx.fillRect(X - 2, Y + sign * R - (sign < 0 ? 39 : 12), 4, 51);
      ctx.fillStyle = colors.ink;
      ctx.fillRect(X + 2, Y + sign * R - (sign < 0 ? 39 : 12), 2, 51);
    }
    const opp = motion
      ? rivalPhase(previous) + (1 + rivalPhase(s) - rivalPhase(previous)) * t
      : rivalPhase(s);
    station(motion ? t : 0, s.order.length, colors.own, false);
    station(opp, 4, colors.rival, true);
    ctx.restore();
    word('L A P', X, Y - 15, 15, '#b0c7b7');
    word(String(s.lap).padStart(2, '0') + ' / ' + laps, X, Y + 28, 47, '#ecf1d4', 'center', 800);
    if (t < 1) raf = requestAnimationFrame(frame);
  }
  frame(start);
}
