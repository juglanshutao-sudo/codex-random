/* Positions are in board units. The feeder releases to the right at 215 units/s. */
(function (root) {
  'use strict';

  const constants = Object.freeze({
    width: 800, height: 460, sourceY: 32, ballRadius: 8, railRadius: 9,
    launchVX: 215, gravity: 420, restitution: 0.83, maxTime: 8
  });
  const { width, height, sourceY, ballRadius, railRadius, launchVX, gravity, restitution, maxTime } = constants;
  const radius = ballRadius + railRadius;
  const dt = 1 / 240;
  const separation = 0.0001;
  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));

  function prepareRail(bar) {
    const radians = bar.angle * Math.PI / 180;
    const ux = Math.cos(radians);
    const uy = Math.sin(radians);
    const hx = ux * bar.length / 2;
    const hy = uy * bar.length / 2;
    return {
      bar, ux, uy, ax: bar.x - hx, ay: bar.y - hy, bx: bar.x + hx, by: bar.y + hy,
      left: bar.x - Math.abs(hx) - radius, right: bar.x + Math.abs(hx) + radius,
      top: bar.y - Math.abs(hy) - radius, bottom: bar.y + Math.abs(hy) + radius
    };
  }

  // Sweep the ball center against a rail expanded by its radius. The two offset
  // faces and the two round caps cover the entire capsule, including grazing hits.
  function sweepRail(x, y, dx, dy, rail) {
    if (Math.max(x, x + dx) < rail.left || Math.min(x, x + dx) > rail.right ||
        Math.max(y, y + dy) < rail.top || Math.min(y, y + dy) > rail.bottom) return null;

    const { ax, ay, bx, by, ux, uy, bar } = rail;
    const along = (x - ax) * ux + (y - ay) * uy;
    const side = (y - ay) * ux - (x - ax) * uy;
    const across = dy * ux - dx * uy;
    const nearest = clamp(along, 0, bar.length);
    const nearX = x - (ax + ux * nearest);
    const nearY = y - (ay + uy * nearest);
    const dist = Math.hypot(nearX, nearY);

    if (dist < radius - separation / 2) {
      const nx = dist > 1e-8 ? nearX / dist : uy;
      const ny = dist > 1e-8 ? nearY / dist : -ux;
      return { f: 0, nx, ny, push: radius - dist, bar };
    }

    let first = null;
    if (Math.abs(across) > 1e-12) {
      const sign = across < 0 ? 1 : -1;
      const f = (sign * radius - side) / across;
      if (f >= 0 && f <= 1) {
        const s = along + f * (dx * ux + dy * uy);
        if (s >= 0 && s <= bar.length) first = { f, nx: -sign * uy, ny: sign * ux, bar };
      }
    }

    const a = dx * dx + dy * dy;
    if (a < 1e-16) return first;
    for (let end = 0; end < 2; end++) {
      const rx = x - (end ? bx : ax);
      const ry = y - (end ? by : ay);
      const b = rx * dx + ry * dy;
      const c = rx * rx + ry * ry - radius * radius;
      const disc = b * b - a * c;
      if (b >= 0 || disc < 0) continue;
      // Equivalent to (-b - sqrt(disc))/a, stable at near-zero contact times.
      const f = c / (-b + Math.sqrt(disc));
      if (f < 0 || f > 1 || (first && f >= first.f)) continue;
      const movedAlong = along + f * (dx * ux + dy * uy);
      if (end ? movedAlong < bar.length : movedAlong > 0) continue;
      first = { f, nx: (rx + f * dx) / radius, ny: (ry + f * dy) / radius, bar };
    }
    return first;
  }

  // Side walls and the ceiling return the ball. The open bottom ends the run
  // when the whole ball has left the canvas. A trapped edited score stops at 8s.
  function boundary(x, y, dx, dy) {
    let contact = null;
    if (dx < 0 && x + dx <= ballRadius) contact = { f: (ballRadius - x) / dx, nx: 1, ny: 0 };
    if (dx > 0 && x + dx >= width - ballRadius) contact = { f: (width - ballRadius - x) / dx, nx: -1, ny: 0 };
    if (dy < 0 && y + dy <= ballRadius) {
      const f = (ballRadius - y) / dy;
      if (!contact || f < contact.f) contact = { f, nx: 0, ny: 1 };
    }
    if (dy > 0 && y + dy >= height + ballRadius) {
      const f = (height + ballRadius - y) / dy;
      if (!contact || f < contact.f) contact = { f, exit: true };
    }
    return contact;
  }

  function simulate(score) {
    const rails = score.bars.map(prepareRail);
    let x = clamp(score.sourceX, ballRadius, width - ballRadius);
    let y = sourceY;
    let vx = launchVX;
    let vy = 0;
    let time = 0;
    const frames = [];
    const hits = [];
    const lastSound = new Map();

    function recordFrame() {
      const frame = { t: time, x, y };
      if (frames.length && Math.abs(frames[frames.length - 1].t - time) < 1e-9) {
        frames[frames.length - 1] = frame;
      } else {
        frames.push(frame);
      }
    }

    recordFrame();
    for (let tick = 1; tick <= Math.round(maxTime / dt); tick++) {
      const end = tick * dt;
      let remaining = end - time;
      // The chord of the ballistic arc differs by <0.001 board units per tick.
      // Resolve successive contacts inside the same tick, including rail/wall corners.
      for (let encounter = 0; remaining > 1e-9 && encounter < 6; encounter++) {
        const dx = vx * remaining;
        const dy = (vy + 0.5 * gravity * remaining) * remaining;
        let contact = boundary(x, y, dx, dy);
        for (const rail of rails) {
          const candidate = sweepRail(x, y, dx, dy, rail);
          if (candidate && (!contact || candidate.f < contact.f)) contact = candidate;
        }

        const fraction = contact ? clamp(contact.f, 0, 1) : 1;
        const elapsed = remaining * fraction;
        x += dx * fraction;
        y += dy * fraction;
        vy += gravity * elapsed;
        time += elapsed;
        remaining -= elapsed;
        if (!contact) break;
        if (contact.exit) {
          recordFrame();
          return { frames, hits, duration: time };
        }

        const { nx, ny, bar } = contact;
        const push = contact.push || 0;
        x += nx * (push + separation);
        y += ny * (push + separation);
        const incoming = -(vx * nx + vy * ny);
        if (incoming <= 0) continue;
        if (bar) {
          if (incoming > 32 && time - (lastSound.get(bar.id) ?? -Infinity) > 0.065) {
            hits.push({
              t: time, x: x - nx * ballRadius, y: y - ny * ballRadius,
              barId: bar.id, pitch: bar.pitch, strength: clamp(incoming / 460, 0, 1)
            });
            lastSound.set(bar.id, time);
            recordFrame();
          }
          // Keep most tangential velocity, return a fixed fraction along the normal.
          vx = (vx + incoming * nx) * 0.985 + restitution * incoming * nx;
          vy = (vy + incoming * ny) * 0.985 + restitution * incoming * ny;
        } else {
          vx += (1 + 0.85) * incoming * nx;
          vy += (1 + 0.85) * incoming * ny;
          recordFrame();
        }
      }
      time = end;
      if (tick % 4 === 0) recordFrame();
    }
    return { frames, hits, duration: time };
  }

  const api = { constants, simulate };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.DropPhysics = api;
})(globalThis);
