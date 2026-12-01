/* The instrument uses the same 800 × 460 coordinates as the collision solver. */
(function (root) {
  'use strict';

  const notes = root.DropSound?.pitches || ['C4', 'D4', 'E4', 'G4', 'A4', 'C5', 'D5', 'E5'];
  // Lacquer face, shadow edge and upper bevel for each pitch.
  const palette = [
    ['#ff805b', '#a94834', '#ffb294'], ['#709aff', '#405595', '#acc5ff'],
    ['#80d2b3', '#487e69', '#b0e9ce'], ['#f3c75d', '#a07931', '#ffe3a0'],
    ['#b99be3', '#72568b', '#ddc6f4'], ['#ed97ab', '#975c70', '#fac6d2'],
    ['#76a4ed', '#465f91', '#b5d0f8'], ['#b4d580', '#688647', '#d7ebb6']
  ];
  const svgNS = 'http://www.w3.org/2000/svg';
  let instanceCount = 0;

  function pitchIndex(pitch) {
    if (Number.isInteger(pitch) && pitch >= 0 && pitch < notes.length) return pitch;
    return Math.max(0, notes.indexOf(pitch));
  }

  function color(pitch) {
    return palette[pitchIndex(pitch)][0];
  }

  function svgNode(name, attrs) {
    const node = document.createElementNS(svgNS, name);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    return node;
  }

  function faceMarkup(prefix) {
    const ref = name => 'url(#' + prefix + name + ')';
    const gradients = palette.map(([face, edge, bright], index) =>
      '<linearGradient id="' + prefix + 'pitch' + index + '" x2="0" y2="1" gradientUnits="objectBoundingBox">' +
      '<stop stop-color="' + bright + '"/><stop offset=".19" stop-color="' + face + '"/>' +
      '<stop offset=".80" stop-color="' + face + '"/><stop offset="1" stop-color="' + edge + '"/></linearGradient>'
    ).join('');

    let ticks = '';
    for (let y = 40; y <= 420; y += 10) {
      const extent = y % 50 === 0 ? 8 : y % 20 === 0 ? 5 : 3;
      ticks += 'M8 ' + y + 'h' + extent + 'M792 ' + y + 'h-' + extent;
    }
    const screws = [[13, 13, 25], [787, 13, -24], [13, 447, -20], [787, 447, 34]]
      .map(([x, y, r]) => '<use href="#' + prefix + 'screw" transform="translate(' + x + ' ' + y + ') rotate(' + r + ')" />').join('');

    return `
      <defs>
        <linearGradient id="${prefix}face" x1="0" y1="0" x2="1" y2="1" gradientUnits="objectBoundingBox">
          <stop stop-color="#363a32"/><stop offset=".52" stop-color="#2d312b"/><stop offset="1" stop-color="#262922"/>
        </linearGradient>
        <linearGradient id="${prefix}steel" x2="0" y2="1" gradientUnits="objectBoundingBox">
          <stop stop-color="#a5a498"/><stop offset=".24" stop-color="#65685c"/><stop offset=".74" stop-color="#464a40"/><stop offset="1" stop-color="#272b24"/>
        </linearGradient>
        <radialGradient id="${prefix}marble" cx=".30" cy=".23" r=".85">
          <stop stop-color="#fffceb"/><stop offset=".42" stop-color="#f5eac4"/><stop offset=".77" stop-color="#d6c89b"/><stop offset="1" stop-color="#968c6a"/>
        </radialGradient>
        <radialGradient id="${prefix}glow">
          <stop offset=".32" stop-color="#f8efc9" stop-opacity=".18"/><stop offset="1" stop-color="#f8efc9" stop-opacity="0"/>
        </radialGradient>
        <pattern id="${prefix}holes" width="22" height="22" patternUnits="userSpaceOnUse" x="4" y="4">
          <circle cx="11" cy="11.7" r="1.22" fill="#eee8d3" opacity=".16"/>
          <circle cx="11" cy="11" r="1.2" fill="#191d18"/>
          <circle cx="11" cy="10.6" r=".67" fill="#121611" opacity=".7"/>
        </pattern>
        <pattern id="${prefix}grain" width="13" height="17" patternUnits="userSpaceOnUse">
          <path d="M1 2h.45m5 4h.5m3 8h.6" stroke="#e8e7cf" stroke-width=".58" opacity=".11"/>
          <path d="M8 2h.6M2 13h.6" stroke="#10150f" stroke-width=".7" opacity=".26"/>
        </pattern>
        <g id="${prefix}screw">
          <circle cy=".7" r="3.25" fill="#76786c" opacity=".55"/>
          <circle r="3.25" fill="#1d211c"/><circle cy="-.15" r="2.45" fill="${ref('steel')}"/>
          <path d="M-1.45 0h2.9" stroke="#22261e" stroke-width=".85" stroke-linecap="round"/>
        </g>
        ${gradients}
      </defs>
      <style>
        .db-scenery,.db-trail,.db-contacts,.db-moving,.db-next,.db-mobile-pitch {pointer-events:none}
        .db-bar {cursor:grab;outline:none;touch-action:none}
        .db-bar>* {pointer-events:none}
        .db-bar .db-hitbox {pointer-events:stroke;touch-action:none;stroke-width:30px;vector-effect:non-scaling-stroke}
        .db-bar:active,.db-dragging .db-bar {cursor:grabbing}
        .db-rim,.db-keyfocus,.db-sounding {display:none}
        .db-bar[data-selected] .db-rim,.db-bar:hover .db-rim,.db-bar:focus-visible .db-keyfocus,
        .db-bar[data-sounding] .db-sounding {display:block}
        .db-trigger {outline:none}
        .db-trigger[role=button] {cursor:pointer}
        .db-trigger:focus-visible .db-keyfocus {display:block}
        @media (pointer:coarse) {.db-bar .db-hitbox {stroke-width:44px}}
      </style>
      <g class="db-scenery" aria-hidden="true">
        <rect width="800" height="460" fill="${ref('face')}"/>
        <rect x="4" y="4" width="792" height="452" fill="${ref('grain')}"/>
        <rect x="20" y="8" width="760" height="444" fill="${ref('holes')}"/>
        <rect x=".7" y=".7" width="798.6" height="458.6" rx="2" fill="none" stroke="#121610" stroke-opacity=".72"/>
        <path d="M2 458V2H798" fill="none" stroke="#9b9f8e" stroke-opacity=".17"/>
        <path d="${ticks}" fill="none" stroke="#929586" stroke-width=".85" opacity=".65"/>
        ${screws}
      </g>
      <g class="db-trail" aria-hidden="true">
        <path fill="none" stroke="#e8e5cf" stroke-width="2" stroke-opacity=".51" stroke-linecap="round" stroke-dasharray=".3 6.8"/>
        <path class="db-flight" fill="none" stroke="#f8edc9" stroke-width="2.35" stroke-linecap="round" stroke-dasharray="1 4.5"/>
        <path class="db-arrow" d="m-4-3.2 4.8 3.2-4.8 3.2" fill="none" stroke="#fff2cf" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round"/>
      </g>
      <g class="db-bars"></g>
      <g class="db-contacts" aria-hidden="true"></g>
      <g class="db-next" aria-hidden="true">
        <path class="db-leader" fill="none" stroke="#ece3c5" stroke-width="1" vector-effect="non-scaling-stroke"/>
        <g class="db-number">
          <circle r="8.2" fill="#f7edce" stroke="#24281e" stroke-width="1.4"/>
          <text y="3.7" text-anchor="middle" font-family="ui-monospace,monospace" font-size="11" font-weight="700" fill="#272b21"></text>
        </g>
      </g>
      <g class="db-mobile-pitch" aria-hidden="true" display="none">
        <rect x="-11" y="-7.5" width="22" height="15" rx="2" fill="#282c25" stroke-width=".8"/>
        <text y="3.7" text-anchor="middle" font-family="ui-monospace,monospace" font-size="11" font-weight="700"></text>
      </g>
      <g class="db-trigger">
        <rect x="-49" y="-21" width="66" height="43" rx="5" fill="transparent"/>
        <rect class="db-keyfocus" x="-50" y="-22" width="69" height="45" rx="6" fill="none" stroke="#fff1bb" stroke-dasharray="3 3"/>
        <g class="db-housing">
        <path d="M-43-14h24l6 6h9v3h-12v10H4v4h-19l-5 6h-23z" transform="translate(1 2.5)" fill="#141913" opacity=".75"/>
        <path d="M-44-16h24l7 7h9v4h-12V5H4v4h-18l-6 7h-24z" fill="${ref('steel')}" stroke="#20241d" stroke-width="1.4" stroke-linejoin="round"/>
        <path d="M-43-15h23l7 7h8M-16 6H3" fill="none" stroke="#b5b3a2" stroke-width="1.1" opacity=".8"/>
        <rect x="-40" y="-10" width="19" height="20" rx="3" fill="#292c25" stroke="#808276" stroke-width=".7"/>
        <path d="M-36-6v12m4-12v12m4-12v12m4-12v12" fill="none" stroke="#606455" stroke-width="1.5"/>
        <circle cx="-38" cy="-13" r="1.1" fill="#b7b7a5"/><circle cx="-38" cy="13" r="1.1" fill="#33372c"/>
        <path d="M-13-3h7v6h-7z" fill="#9b9a85" stroke="#44463b" stroke-width=".8"/>
        </g>
        <g class="db-compact-housing" display="none">
          <path d="M-15-19h8v12h5v3h-5v9H4v4h-19z" fill="${ref('steel')}" stroke="#23271e" stroke-width="1.2"/>
          <path d="M-14-18h6m-6 4h5m-5 3h5M-8 6H3" stroke="#a3a392" stroke-width="1.1"/>
        </g>
      </g>
      <g class="db-moving" aria-hidden="true">
        <circle class="db-impact" fill="none" stroke="#fff2bd" stroke-width="1.6" display="none"/>
        <g class="db-ball">
          <circle r="18" fill="${ref('glow')}"/><ellipse cx="1" cy="4" rx="8.8" ry="7" fill="#181b13" opacity=".63"/>
          <circle r="8" fill="${ref('marble')}" stroke="#f6edcd" stroke-opacity=".75" stroke-width=".8"/>
          <ellipse cx="-2.3" cy="-3.1" rx="2.15" ry="1.2" transform="rotate(-27 -2.3 -3.1)" fill="#fffef4"/>
        </g>
      </g>`;
  }

  function makeBar(id, prefix) {
    const node = svgNode('g', {
      class: 'db-bar', 'data-bar': id, tabindex: 0, role: 'button', 'aria-pressed': 'false'
    });
    node.innerHTML = `
      <rect class="db-shadow" fill="#10150f" opacity=".56" rx="10"/>
      <rect class="db-keyfocus" fill="none" stroke="#fff3b7" stroke-width="2" rx="14.5"/>
      <rect class="db-rim" fill="none" stroke="#f7ecd0" stroke-opacity=".9" stroke-dasharray="3 3.5" stroke-width="1" rx="12.5"/>
      <rect class="db-lip" rx="9" stroke="#151913" stroke-width="1.3"/>
      <rect class="db-face" rx="8.4"/>
      <path class="db-glint" fill="none" stroke="#fff4db" stroke-opacity=".44" stroke-linecap="round" stroke-width=".8"/>
      <g class="db-fasteners" fill="#292d26" pointer-events="none"></g>
      <text class="db-note" y="3.1" dominant-baseline="auto" fill="#22261f" font-family="ui-monospace, SFMono-Regular, Consolas, monospace" font-weight="700" font-size="12" letter-spacing=".45"></text>
      <path class="db-grip" fill="none" stroke="#23261e" stroke-opacity=".32" stroke-linecap="round" stroke-width="1.05"/>
      <rect class="db-sounding" rx="9" fill="#fff9d4" fill-opacity=".20" stroke="#fff2bc" stroke-width="1.5"/>
      <path class="db-hitbox" stroke="transparent" stroke-linecap="round" fill="none"/>
    `;
    const part = name => node.querySelector('.db-' + name);
    const els = Object.fromEntries(['shadow', 'keyfocus', 'rim', 'lip', 'face', 'glint', 'fasteners', 'note', 'grip', 'sounding', 'hitbox'].map(k => [k, part(k)]));
    for (let i = 0; i < 2; i++) {
      const pin = svgNode('g', {});
      pin.innerHTML = '<circle cy=".45" r="3.35" fill="#fff8df" opacity=".35"/>' +
        '<circle r="3.15" fill="#3a3c31"/><circle cy="-.05" r="2.35" fill="url(#' + prefix + 'steel)"/>' +
        '<path d="M-1.45 .55l2.9-1.1" stroke="#272b23" stroke-width=".8" stroke-linecap="round"/>';
      els.fasteners.appendChild(pin);
    }
    return { node, els, length: null, pitch: null };
  }

  function setAttrs(node, attrs) {
    for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
  }

  function updateBar(draw, bar, selected, prefix, index) {
    const { node, els } = draw;
    node.setAttribute('transform', 'translate(' + bar.x + ' ' + bar.y + ') rotate(' + bar.angle + ')');
    node.toggleAttribute('data-selected', selected);
    node.setAttribute('aria-pressed', String(selected));
    const p = pitchIndex(bar.pitch);
    if (draw.pitch !== p || draw.index !== index) {
      els.lip.setAttribute('fill', palette[p][1]);
      els.face.setAttribute('fill', 'url(#' + prefix + 'pitch' + p + ')');
      els.note.textContent = notes[p];
      node.setAttribute('aria-label', '音条 ' + (index + 1) + '，' + notes[p] + '。方向键移动，按住 Shift 加大步幅。');
      draw.pitch = p;
      draw.index = index;
    }
    if (draw.length === bar.length) return;
    draw.length = bar.length;
    const half = bar.length / 2;
    const rect = (part, x, y, width, height) => setAttrs(els[part], { x, y, width, height });
    rect('shadow', -half - 8, -6, bar.length + 18, 19);
    rect('keyfocus', -half - 14.5, -14.5, bar.length + 29, 29);
    rect('rim', -half - 12.5, -12.5, bar.length + 25, 25);
    rect('lip', -half - 9, -9, bar.length + 18, 18);
    rect('face', -half - 8.6, -8.8, bar.length + 17.2, 15.8);
    rect('sounding', -half - 9, -9, bar.length + 18, 18);
    els.glint.setAttribute('d', 'M' + (-half + 1) + ' -7.6H' + (half - 1));
    els.fasteners.children[0].setAttribute('transform', 'translate(' + (-half + 1) + ' -.5)');
    els.fasteners.children[1].setAttribute('transform', 'translate(' + (half - 1) + ' -.5)');
    els.note.setAttribute('x', -half + 13);
    let grip = '';
    for (let i = 0; i < 3; i++) grip += 'M' + (half - 22 + i * 3) + ' -3v5';
    els.grip.setAttribute('d', grip);
    els.hitbox.setAttribute('d', 'M' + (-half) + ' 0H' + half);
  }

  // Return the index of the last sample at or before the supplied time.
  function sampleIndex(samples, time) {
    let lo = -1;
    let hi = samples.length;
    while (lo + 1 < hi) {
      const mid = (lo + hi) >> 1;
      if (samples[mid].t <= time) lo = mid;
      else hi = mid;
    }
    return lo;
  }

  function trace(frames) {
    return frames.map((p, i) => (i ? 'L' : 'M') + p.x.toFixed(1) + ' ' + p.y.toFixed(1)).join('');
  }

  function railDistance(p, bar) {
    const a = bar.angle * Math.PI / 180, ux = Math.cos(a), uy = Math.sin(a);
    const dx = p.x - bar.x, dy = p.y - bar.y;
    const along = Math.max(-bar.length / 2, Math.min(bar.length / 2, dx * ux + dy * uy));
    return Math.hypot(dx - along * ux, dy - along * uy);
  }

  function create(svg, callbacks = {}) {
    const prefix = 'drop-board-' + (++instanceCount) + '-';
    svg.setAttribute('viewBox', '0 0 800 460');
    svg.innerHTML = faceMarkup(prefix);
    const inBoard = selector => svg.querySelector('.db-' + selector);
    const barsLayer = inBoard('bars');
    const trail = inBoard('trail');
    const contacts = inBoard('contacts');
    const trigger = inBoard('trigger');
    const ball = inBoard('ball');
    const impact = inBoard('impact');
    const flight = inBoard('flight');
    const arrow = inBoard('arrow');
    const next = inBoard('next');
    const leader = inBoard('leader');
    const number = inBoard('number');
    const mobilePitch = inBoard('mobile-pitch');
    const path = trail.querySelector('path');
    const drawings = new Map();
    let score, simulation, selected, drag;
    let playingBar = null;
    let atTime = null;
    let prefersReduced = false;
    let previewRequest = 0;
    let trailVisible = true, indicated = -2;
    let boardWidth = svg.getBoundingClientRect().width || 800;

    // Annotations keep their screen size while their anchors stay in physics coordinates.
    function placePitch(scale, marker) {
      const b = score.bars.find(bar => bar.id === selected);
      if (!b || boardWidth > 540) {
        mobilePitch.setAttribute('display', 'none');
        return;
      }
      const a = b.angle * Math.PI / 180, ux = Math.cos(a), uy = Math.sin(a);
      const end = b.length / 2 + 9 + 15 * scale, side = 9 + 12 * scale;
      const candidates = [[-end, 0], [end, 0], [-b.length / 4, side], [-b.length / 4, -side]];
      let best, bestRoom = -Infinity;
      for (const [u, v] of candidates) {
        const x = Math.max(13 * scale, Math.min(800 - 13 * scale, b.x + ux * u - uy * v));
        const y = Math.max(10 * scale, Math.min(460 - 10 * scale, b.y + uy * u + ux * v));
        const room = Math.min(...score.bars.map(rail => railDistance({ x, y }, rail) - 9 - 12 * scale),
          marker ? Math.hypot(x - marker.x, y - marker.y) - 21 * scale : Infinity);
        if (room > bestRoom) {
          best = { x, y };
          bestRoom = room;
        }
        if (room >= 0) break;
      }
      setAttrs(mobilePitch, { display: 'inline', transform: 'translate(' + best.x + ' ' + best.y + ') scale(' + scale + ')' });
      mobilePitch.querySelector('rect').setAttribute('stroke', color(b.pitch));
      const label = mobilePitch.querySelector('text');
      label.setAttribute('fill', color(b.pitch));
      label.textContent = notes[pitchIndex(b.pitch)];
    }

    function indicate(index) {
      if (index === indicated) return;
      indicated = index;
      const scale = Math.min(4, Math.max(.75, 800 / boardWidth));
      const hit = trailVisible && simulation.hits[index];
      next.setAttribute('display', hit ? 'inline' : 'none');
      arrow.setAttribute('display', 'none');
      if (!hit) {
        flight.removeAttribute('d');
        placePitch(scale, null);
        return;
      }
      const frames = simulation.frames;
      const start = index ? sampleIndex(frames, simulation.hits[index - 1].t) : 0;
      const end = sampleIndex(frames, hit.t);
      flight.setAttribute('d', trace(frames.slice(start, end + 1)));
      const stop = frames[end];
      const normal = Math.atan2(stop.y - hit.y, stop.x - hit.x);
      const mx = Math.max(10 * scale, Math.min(800 - 10 * scale, hit.x + (Math.cos(normal) * 21 + 7) * scale));
      const my = Math.max(10 * scale, Math.min(460 - 10 * scale, hit.y + Math.sin(normal) * 21 * scale));
      leader.setAttribute('d', 'M' + hit.x + ' ' + hit.y + 'L' + mx + ' ' + my);
      number.setAttribute('transform', 'translate(' + mx + ' ' + my + ') scale(' + scale + ')');
      number.querySelector('text').textContent = index + 1;
      const middle = Math.floor((start + end) / 2);
      const p = frames[middle], q = frames[middle + 1];
      if (q && Math.hypot(p.x - stop.x, p.y - stop.y) > 18 * scale &&
          Math.hypot(p.x - frames[start].x, p.y - frames[start].y) > 16 * scale) {
        const degrees = Math.atan2(q.y - p.y, q.x - p.x) * 180 / Math.PI;
        setAttrs(arrow, { display: 'inline', transform: 'translate(' + p.x + ' ' + p.y + ') rotate(' + degrees + ') scale(' + scale + ')' });
      }
      placePitch(scale, { x: mx, y: my });
    }

    new ResizeObserver(entries => {
      const width = entries[0].contentRect.width;
      if (!width || width === boardWidth) return;
      boardWidth = width;
      indicated = -2;
      if (simulation) frame(atTime, prefersReduced);
    }).observe(svg);

    if (callbacks.play) {
      setAttrs(trigger, { role: 'button', tabindex: 0, 'aria-label': '释放滚珠' });
      trigger.addEventListener('click', () => callbacks.play());
      trigger.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          if (!e.repeat) callbacks.play();
        }
      });
    } else {
      trigger.setAttribute('aria-hidden', 'true');
    }

    function frame(time, reducedMotion = false) {
      atTime = time;
      prefersReduced = reducedMotion;
      if (!score || !simulation) return;
      const hitIndex = time == null ? -1 : sampleIndex(simulation.hits, time);
      indicate(hitIndex + 1);
      const hit = simulation.hits[hitIndex];
      const age = hit ? time - hit.t : Infinity;
      const barId = age < .24 ? hit.barId : null;
      if (playingBar !== barId) {
        drawings.get(playingBar)?.node.removeAttribute('data-sounding');
        drawings.get(barId)?.node.setAttribute('data-sounding', '');
        playingBar = barId;
      }
      let { x, y } = simulation.frames[0];
      if (time != null && simulation.frames.length) {
        const t = reducedMotion && time < simulation.duration ? (hit ? hit.t : 0) : time;
        const samples = simulation.frames;
        const idx = Math.max(0, sampleIndex(samples, t));
        const a = samples[idx], b = samples[idx + 1] || a;
        const blend = b.t > a.t ? Math.max(0, Math.min(1, (t - a.t) / (b.t - a.t))) : 0;
        x = a.x + (b.x - a.x) * blend;
        y = a.y + (b.y - a.y) * blend;
      }
      ball.setAttribute('transform', 'translate(' + x.toFixed(2) + ' ' + y.toFixed(2) + ')');
      const pulse = Boolean(hit && !reducedMotion && age < .25);
      if (pulse) {
        setAttrs(impact, { cx: hit.x, cy: hit.y, r: (5 + age * 62).toFixed(2), opacity: (.85 * (1 - age / .25)).toFixed(3), display: 'inline' });
      } else {
        impact.setAttribute('display', 'none');
      }
    }

    function render(nextScore, nextSimulation, selectedId, showTrail = true) {
      const changed = nextSimulation !== simulation;
      score = nextScore;
      selected = selectedId;
      simulation = nextSimulation;
      trailVisible = showTrail;
      indicated = -2;
      const live = new Set(score.bars.map(bar => bar.id));
      for (const [id, draw] of drawings) {
        if (!live.has(id)) {
          draw.node.remove();
          drawings.delete(id);
        }
      }
      score.bars.forEach((bar, i) => {
        if (!drawings.has(bar.id)) {
          const draw = makeBar(bar.id, prefix);
          drawings.set(bar.id, draw);
          barsLayer.appendChild(draw.node);
        }
        updateBar(drawings.get(bar.id), bar, bar.id === selected, prefix, i);
      });
      if (changed) {
        path.setAttribute('d', trace(simulation.frames));
        contacts.replaceChildren(...simulation.hits.map(hit =>
          svgNode('circle', { cx: hit.x, cy: hit.y, r: 2.1, fill: '#fcf0cf', stroke: '#34382e', 'stroke-width': .8 })));
      }
      trail.setAttribute('display', showTrail ? 'inline' : 'none');
      contacts.setAttribute('display', showTrail ? 'inline' : 'none');
      trigger.setAttribute('transform', 'translate(' + score.sourceX + ' 32)');
      inBoard('housing').setAttribute('display', score.sourceX < 45 ? 'none' : 'inline');
      inBoard('compact-housing').setAttribute('display', score.sourceX < 45 ? 'inline' : 'none');
      frame(atTime, prefersReduced);
    }

    function point(e) {
      const matrix = svg.getScreenCTM();
      if (!matrix) return null;
      const coords = svg.createSVGPoint();
      coords.x = e.clientX;
      coords.y = e.clientY;
      return coords.matrixTransform(matrix.inverse());
    }

    function barAt(p) {
      // Choose the nearest centerline when enlarged touch targets overlap.
      let best, nearest = Infinity;
      for (const b of score.bars) {
        const distance = railDistance(p, b);
        if (distance < nearest) {
          nearest = distance;
          best = b;
        }
      }
      return best;
    }

    function track(e) {
      const p = point(e);
      if (!p) return;
      if (!drag.moved && Math.hypot(e.clientX - drag.clientX, e.clientY - drag.clientY) < 3) return;
      drag.moved = true;
      drag.x = p.x - drag.offsetX;
      drag.y = p.y - drag.offsetY;
    }

    function finish(e, cancel) {
      if (!drag || (e.pointerId != null && e.pointerId !== drag.pointerId)) return;
      if (!cancel) track(e);
      const previous = drag;
      drag = null;
      if (previewRequest) cancelAnimationFrame(previewRequest);
      previewRequest = 0;
      svg.classList.remove('db-dragging');
      if (svg.hasPointerCapture(previous.pointerId)) svg.releasePointerCapture(previous.pointerId);
      if (cancel) callbacks.cancelMove?.();
      else if (previous.moved) callbacks.commitMove?.(previous.id, previous.x, previous.y);
    }

    svg.addEventListener('pointerdown', e => {
      if (drag || !e.isPrimary || e.button !== 0 || !e.target.closest('[data-bar]')) return;
      const p = point(e);
      if (!p) return;
      const bar = barAt(p);
      if (!bar) return;
      e.preventDefault();
      if (selected !== bar.id) callbacks.select?.(bar.id);
      drawings.get(bar.id)?.node.focus({ preventScroll: true });
      drag = {
        id: bar.id, pointerId: e.pointerId, clientX: e.clientX, clientY: e.clientY,
        offsetX: p.x - bar.x, offsetY: p.y - bar.y, x: bar.x, y: bar.y, moved: false
      };
      svg.setPointerCapture(e.pointerId);
      svg.classList.add('db-dragging');
    });

    // Some touch browsers start scrolling on an SVG shape even when it has
    // touch-action:none. Keep ordinary page scrolling available on the board face.
    svg.addEventListener('touchstart', e => {
      if (drag && e.cancelable) e.preventDefault();
    }, { passive: false });

    svg.addEventListener('pointermove', e => {
      if (!drag || e.pointerId !== drag.pointerId) return;
      track(e);
      if (drag.moved && !previewRequest) {
        previewRequest = requestAnimationFrame(() => {
          previewRequest = 0;
          if (drag) callbacks.previewMove?.(drag.id, drag.x, drag.y);
        });
      }
    });
    svg.addEventListener('pointerup', e => finish(e, false));
    svg.addEventListener('pointercancel', e => finish(e, true));
    svg.addEventListener('lostpointercapture', e => finish(e, true));
    svg.addEventListener('click', e => {
      // Assistive technologies can activate SVG buttons without a pointer.
      if (e.detail !== 0) return;
      const el = e.target.closest('[data-bar]');
      const bar = el && score.bars.find(b => String(b.id) === el.dataset.bar);
      if (bar && selected !== bar.id) callbacks.select?.(bar.id);
    });
    svg.addEventListener('keydown', e => {
      if (drag && e.key === 'Escape') {
        e.preventDefault();
        finish(e, true);
        return;
      }
      const el = e.target.closest('[data-bar]');
      if (!el) return;
      const id = score.bars.find(bar => String(bar.id) === el.dataset.bar)?.id;
      if (id == null) return;
      const vectors = { ArrowUp: [0, -1], ArrowRight: [1, 0], ArrowDown: [0, 1], ArrowLeft: [-1, 0] };
      if (e.key === 'Enter' || e.key === ' ' || vectors[e.key]) {
        e.preventDefault();
        if ((e.key === 'Enter' || e.key === ' ') && e.repeat) return;
        if (selected !== id) callbacks.select?.(id);
        if (e.key === ' ') callbacks.play?.();
        if (vectors[e.key]) {
          const [dx, dy] = vectors[e.key];
          const unit = e.shiftKey ? 10 : 2;
          callbacks.nudge?.(id, dx * unit, dy * unit);
        }
      }
    });
    return { render, frame, focusBar: id => drawings.get(id)?.node.focus({ preventScroll: true }) };
  }

  root.DropBoard = { create, color };
})(globalThis);
