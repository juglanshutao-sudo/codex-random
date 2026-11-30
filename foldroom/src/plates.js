/* Original two-ink illustrations for Foldroom. All measurements are plate units. */
(() => {
  'use strict';

  const TAU = Math.PI * 2;

  function path(ctx, description, fill, stroke, width = 1) {
    const outline = new Path2D(description);
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill(outline);
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = width;
      ctx.stroke(outline);
    }
    return outline;
  }

  function ellipse(ctx, x, y, rx, ry, fill, angle = 0) {
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, angle, 0, TAU);
    ctx.fillStyle = fill;
    ctx.fill();
  }

  function disc(ctx, x, y, radius, color) {
    ellipse(ctx, x, y, radius, radius, color);
  }

  function random(seed) {
    return () => {
      seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
      return seed / 4294967296;
    };
  }

  function clipped(ctx, boundary, draw) {
    ctx.save();
    ctx.clip(boundary);
    draw();
    ctx.restore();
  }

  // Small uneven flecks reproduce a worn matrix at either screen or print scale.
  function flecks(ctx, x, y, w, h, count, color, seed, size = .7) {
    const roll = random(seed);
    ctx.fillStyle = color;
    ctx.beginPath();
    for (let i = 0; i < count; i++) {
      const cx = x + roll() * w;
      const cy = y + roll() * h;
      const radius = (.23 + roll() * .77) * size;
      const height = radius * (.45 + roll() * .55);
      ctx.moveTo(cx + radius, cy - height * .35);
      ctx.lineTo(cx + radius * .25, cy + height);
      ctx.lineTo(cx - radius, cy + height * .35);
      ctx.lineTo(cx - radius * .2, cy - height);
      ctx.closePath();
    }
    ctx.fill();
  }

  function star(ctx, x, y, r, color) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(r, r);
    path(ctx, 'M0 -1 Q.07 -.13 .72 0 Q.09 .09 0 1 Q-.08 .12 -.72 0 Q-.1 -.12 0 -1Z', color);
    ctx.restore();
  }

  const forewing = 'M197 125 C184 106 171 85 150 72 C117 53 72 31 29 35 C24 35 22 38 25 43 C34 66 52 92 70 108 C86 123 103 135 122 141 C144 149 175 145 196 137Z';
  const hindwing = 'M196 127 C181 116 157 111 137 116 C110 122 89 141 77 159 Q73 166 81 172 Q80 181 90 184 Q94 194 103 192 Q111 202 121 198 Q132 205 140 199 Q153 201 160 193 Q170 193 174 183 Q187 178 187 164 Q196 151 196 127Z';

  function hind(ctx, p, seed) {
    const { ink, paper, accent } = p;
    const outline = path(ctx, hindwing, ink);
    clipped(ctx, outline, () => {
      path(ctx, 'M82 160 Q101 131 134 126 Q161 120 192 131 Q164 142 151 153 Q126 150 107 168 Q98 166 82 160Z', paper);
      path(ctx, 'M84 164 Q100 167 106 173 Q127 154 151 157 Q167 144 185 139 Q174 150 162 166 Q143 168 135 180 Q120 176 104 185 Q94 175 84 176Z', accent);
      path(ctx, 'M87 179 Q95 181 103 186 L108 185 Q120 178 133 183 Q145 168 161 169 Q176 154 185 146 Q180 162 167 177 Q152 177 141 192 Q124 187 113 194 Q100 190 87 179Z', paper);
      for (let i = 0; i < 10; i++) {
        const x = 74 + i * 10.7;
        const y = 167 + Math.sin(i * .34) * 26;
        path(ctx, 'M190 132 Q' + (150 - i * 2) + ' ' + (133 + i * 2) + ' ' + x + ' ' + y, null, ink, i % 3 ? .8 : 1.5);
      }
      const roll = random(seed);
      for (let i = 0; i < 65; i++) {
        const x = 76 + roll() * 85;
        const y = 147 + roll() * 44;
        const dx = 2 + roll() * 4;
        path(ctx, 'M' + x + ' ' + y + 'q' + dx / 2 + ' -2 ' + dx + ' -3', null, ink, .55);
      }
      flecks(ctx, 75, 119, 112, 82, 610, paper, seed + 30, .81);
    });
    ctx.save();
    ctx.translate(126, 148);
    ctx.rotate(-.44);
    ellipse(ctx, 0, 0, 12, 9, ink);
    ellipse(ctx, -1, -.5, 8.8, 6.4, accent);
    ellipse(ctx, .4, -.6, 5, 3.7, ink);
    ellipse(ctx, -2, -2.4, 2.4, 1, paper);
    ctx.restore();
  }

  function fore(ctx, p, seed) {
    const { ink, paper } = p;
    const outline = path(ctx, forewing, ink);
    clipped(ctx, outline, () => {
      // Ivory wing cells have individually cut edges and follow the venation.
      const cells = [
        'M30 40 Q60 37 93 51 Q77 49 64 49 Q47 42 30 40Z',
        'M34 45 Q50 50 63 54 Q60 59 60 65 Q45 58 34 45Z',
        'M39 55 Q51 64 60 69 Q59 73 62 82 Q49 72 39 55Z',
        'M51 76 Q57 82 65 86 Q66 92 73 101 Q60 92 51 76Z',
        'M66 52 Q82 52 103 60 Q95 61 89 66 Q78 62 66 52Z',
        'M64 56 Q73 64 86 69 Q83 76 84 83 Q73 75 64 68Z',
        'M65 72 Q76 82 85 87 Q86 94 93 101 Q77 94 67 84Z',
        'M70 91 Q84 101 97 105 Q99 110 109 119 Q86 109 78 101Z',
        'M95 66 Q106 59 118 65 Q134 71 140 78 Q121 76 111 80 Q101 73 95 66Z',
        'M91 71 Q100 79 108 84 Q105 90 107 97 Q96 92 90 85 Q87 78 91 71Z',
        'M90 90 Q98 99 111 103 Q117 113 128 120 Q106 114 99 106Z',
        'M102 114 Q117 123 135 126 Q143 132 154 136 Q128 133 115 124Z',
        'M116 83 Q132 78 145 83 Q159 89 166 100 Q145 97 131 100 Q122 93 116 83Z',
        'M113 88 Q120 100 130 105 Q146 107 161 119 Q142 116 129 113 Q119 106 113 98Z',
        'M137 105 Q152 101 169 106 Q180 116 188 125 Q170 120 161 115Z',
        'M131 118 Q155 123 172 128 Q181 132 190 133 Q167 136 151 130Z'
      ];
      cells.forEach(cell => path(ctx, cell, paper));
      for (const contour of [
        'M31 39 Q86 36 149 74 Q171 87 190 116',
        'M54 80 Q80 113 122 132 Q139 141 169 141',
        'M44 61 Q61 86 71 90',
        'M77 107 Q88 117 103 123',
        'M114 130 Q123 137 133 139'
      ]) path(ctx, contour, null, paper, .85);

      // Engraved clefts in the pale cells turn gradually toward the shoulder.
      for (let i = 0; i < 21; i++) {
        const x = 33 + i * 6.5;
        const y = 39 + i * 2.55;
        path(ctx, 'M' + x + ' ' + y + 'q4 3 10 3.9', null, ink, .57);
      }
      for (const vein of [
        'M34 45 Q68 71 107 89',
        'M45 63 Q77 93 108 102',
        'M67 88 Q99 115 147 127',
        'M95 68 Q112 80 138 86',
        'M119 84 Q139 98 163 104',
        'M118 90 Q139 106 165 117'
      ]) path(ctx, vein, null, ink, .66);
      flecks(ctx, 27, 36, 163, 103, 1350, paper, seed, .79);
      flecks(ctx, 32, 40, 161, 94, 800, ink, seed + 5, .83);
    });
  }

  function moth(ctx, p) {
    disc(ctx, 214, 83, 67, p.accent);
    const moon = new Path2D();
    moon.arc(214, 83, 67, 0, TAU);
    clipped(ctx, moon, () => flecks(ctx, 146, 15, 136, 136, 2150, p.paper, 102, .53));

    ctx.save();
    ctx.translate(200, 125);
    ctx.rotate(-.073);
    ctx.translate(-200, -125);
    for (let side = 0; side < 2; side++) {
      ctx.save();
      if (side) {
        ctx.translate(400, 0);
        ctx.scale(-1, 1);
        ctx.translate(0, 1);
      }
      hind(ctx, p, side ? 331 : 142);
      fore(ctx, p, side ? 77 : 101);
      ctx.restore();
    }
    for (const sign of [-1, 1]) {
      ctx.save();
      ctx.translate(200, 103);
      ctx.scale(sign, 1);
      path(ctx, 'M1 4 Q7 -18 25 -28 Q31 -32 36 -30', null, p.ink, 1.2);
      for (let i = 0; i < 17; i++) {
        const t = i / 18;
        const x = 3 + t * 31;
        const y = 1 - 31 * Math.sin(t * 1.65);
        const length = 1 + 6 * Math.sin(Math.PI * t);
        path(ctx, 'M' + x + ' ' + y + 'q-' + length + ' -.5 -' + length * .87 + ' -' + length * 1.6 + 'M' + x + ' ' + y + 'q1 ' + length * .7 + ' ' + length * 1.08 + ' ' + length * .55, null, p.ink, .85);
      }
      ctx.restore();
    }
    path(ctx, 'M194 126 Q187 136 191 150 Q192 171 200 185 Q203 189 205 181 Q213 161 209 143 Q211 129 204 124Z', p.ink);
    for (let i = 0; i < 8; i++) {
      const y = 140 + i * 5.1;
      const w = 8 - i * .65;
      path(ctx, 'M' + (201 - w) + ' ' + y + 'q' + (w * .48) + ' 2.5 ' + (w * .9) + ' 3q' + (w * .45) + ' -1 ' + (w * .72) + ' -2.5', null, p.paper, i % 3 ? .7 : 1.5);
    }
    path(ctx, 'M191 101 Q192 94 198 95 Q204 92 209 100 Q213 109 207 115 L211 120 L209 121 L212 129 L209 127 L210 134 L207 132 L207 137 L204 134 L203 139 L200 136 L196 139 L195 134 L191 136 L191 130 L187 132 L189 125 L186 127 L189 119 L186 120 L191 111 Q188 107 191 101Z', p.ink);
    ellipse(ctx, 195.4, 100.1, 1.9, 1, p.paper, -.6);
    ellipse(ctx, 204.9, 100.5, 1.4, .8, p.paper, .6);
    const roll = random(98);
    for (let i = 0; i < 68; i++) {
      const x = 191 + roll() * 17;
      const y = 108 + roll() * 23;
      const dx = (x - 200) * .29;
      path(ctx, 'M' + x + ' ' + y + 'q' + dx * .5 + ' 2.5 ' + dx + ' 4', null, p.paper, .42 + roll() * .55);
    }
    ctx.restore();
  }

  function windowPlate(ctx, p) {
    const { paper, ink, accent } = p;
    ctx.translate(0, 10);
    const glazing = 'M113 190 L113 104 A87 86 0 0 1 287 104 L287 190Z';
    path(ctx, 'M96 200 L96 103 A104 102 0 0 1 304 103 L304 200 L311 202 L312 211 L94 211 L89 207 L89 203Z', ink);
    path(ctx, 'M101 194 L101 103 A99 96 0 0 1 299 103 L299 194ZM106 194 L106 103 A94 91 0 0 1 294 103 L294 195', null, paper, 1.1);
    const panes = path(ctx, glazing, paper);
    clipped(ctx, panes, () => {
      disc(ctx, 244, 74, 28, accent);
      flecks(ctx, 114, 14, 174, 178, 1180, ink, 122, .64);
      for (let i = 0; i < 5; i++) {
        const y = 64 + i * 3.4;
        const x = 166 + Math.sin(i * .83) * 7;
        path(ctx, 'M' + (x - 26) + ' ' + y + 'q17 1 32 0q15 -1 24 0', null, ink, .59);
      }
      path(ctx, 'M105 147 Q135 123 158 128 Q177 119 193 115 Q210 108 223 115 Q239 118 251 111 Q274 99 295 105 L301 196 L103 196Z', accent);
      path(ctx, 'M108 154 Q126 134 151 133 Q175 129 191 120 Q208 112 224 120 M130 154 Q150 141 183 133 M234 124 Q254 116 274 113', null, ink, .95);
      path(ctx, 'M99 158 Q125 140 144 147 Q165 153 178 147 Q202 133 217 137 Q237 143 258 129 Q279 120 297 124 L299 198 L99 198Z', ink);
      for (let i = 0; i < 13; i++) {
        const y = 153 + i * 3.5;
        path(ctx, 'M101 ' + y + 'q29 -15 51 -7t43 -4q25 -14 47 -13t51 -14', null, paper, .59);
      }
      path(ctx, 'M112 176 Q160 148 202 165 Q244 175 291 142 L298 201 L103 201Z', ink);
      const roll = random(42);
      for (let i = 0; i < 54; i++) {
        const x = 114 + roll() * 170;
        const y = 176 + roll() * 18;
        path(ctx, 'M' + x + ' ' + y + 'l3 -1', null, paper, .65);
      }
      path(ctx, 'M111 188 L156 152 L185 151 L200 169 L166 171 L165 189Z', ink, paper, 1.3);
      path(ctx, 'M157 155 L166 169 M169 174 L169 182 L175 181 L175 173Z M186 174 L185 181 L191 181 L191 173Z', null, paper, 1.2);
      for (let i = 0; i < 7; i++) {
        const x = 160 + i * 3.5;
        path(ctx, 'M' + x + ' 155l8 12', null, paper, .62);
      }
      for (const [x, y, h] of [[125, 167, 26], [133, 159, 21], [256, 157, 23], [270, 151, 35], [281, 146, 26]]) {
        ctx.save();
        ctx.translate(x, y);
        ctx.scale(h / 32, h / 32);
        path(ctx, 'M0 0 L1 -32 L-5 -20 L-2 -21 L-7 -14 L-3 -15 L-10 -7 L-2 -9 L-3 0Z', ink);
        ctx.restore();
      }
    });
    path(ctx, 'M199 20 L202 20 L204 189 L197 189Z M112 103 L286 103 L286 109 L112 109Z', ink);
    path(ctx, 'M114 110 L285 110 M205 26 L205 186 M92 205 L308 205', null, paper, .85);
    path(ctx, 'M89 214 L313 214 L302 219 L96 219Z', ink);
    const roll = random(36);
    for (let i = 0; i < 110; i++) {
      const a = Math.PI + roll() * Math.PI;
      const r = 92 + roll() * 9;
      const x = 200 + r * Math.cos(a);
      const y = 103 + r * Math.sin(a) * .98;
      path(ctx, 'M' + x + ' ' + y + 'l' + (Math.sin(a) * 2.2) + ' ' + (-Math.cos(a) * 2.2), null, paper, .54);
    }
  }

  function lamp(ctx, p) {
    const { ink, paper, accent } = p;
    const beam = path(ctx, 'M222 101 L272 78 L345 192 Q301 214 203 208 L172 204Z', accent);
    clipped(ctx, beam, () => {
      flecks(ctx, 168, 80, 181, 131, 2900, paper, 101, .85);
      for (let i = 0; i < 7; i++) {
        const x = 172 + i * 24;
        path(ctx, 'M249 90 Q' + (245 + i) + ' 111 ' + x + ' 212', null, paper, .47);
      }
    });
    path(ctx, 'M64 211 Q139 207 196 210 M69 215 Q127 213 169 215 M87 218 L139 218', null, ink, .9);
    path(ctx, 'M73 202 Q77 195 113 194 L114 185 L131 185 L135 194 Q161 194 175 199 L180 204 Q152 211 82 207 Q70 206 73 202Z', ink);
    path(ctx, 'M77 202 Q118 196 172 201 M84 205 Q127 208 164 204', null, paper, 1);
    path(ctx, 'M117 191 L91 122 Q89 118 93 115 L101 114 L132 187Z M131 187 L110 122 L115 118 L141 183Z', ink);
    path(ctx, 'M92 119 L178 43 L186 46 L102 126Z M110 118 L190 55 L195 60 L115 128Z', ink);
    path(ctx, 'M100 116 L177 48 M120 181 L96 124 M119 116 L188 61', null, paper, .95);
    // The tension spring spans the parallel arms.
    path(ctx, 'M111 128 L134 160', null, ink, 1);
    for (let i = 0; i < 11; i++) {
      const x = 111 + i * 2.1;
      const y = 128 + i * 3;
      path(ctx, 'M' + x + ' ' + y + 'q-2.6 3.8 2.4 3.4q3.7 -.4 3.2 -3.3', null, ink, 1.1);
    }
    for (const [x, y, r] of [[101, 120, 10], [186, 52, 9], [126, 186, 7]]) {
      disc(ctx, x, y, r, ink);
      disc(ctx, x, y, r * .58, paper);
      disc(ctx, x, y, r * .36, ink);
      path(ctx, 'M' + (x - 1.8) + ' ' + (y + 1.3) + 'l3.6 -2.6', null, paper, .7);
    }
    path(ctx, 'M187 48 Q190 32 204 32 Q217 32 223 47 L216 52 Q212 39 204 38 Q197 37 193 52Z', ink);
    path(ctx, 'M210 50 L224 43 L232 55 L216 65Z', ink);
    path(ctx, 'M192 107 Q192 80 206 62 Q214 48 228 49 Q244 49 257 61 Q265 68 277 71 L278 77 L196 114 L191 112Z', ink);
    path(ctx, 'M196 105 Q201 77 215 60 Q221 54 226 54 M202 99 Q207 77 217 66 M208 90 Q212 75 219 68 M242 55 Q253 58 261 67', null, paper, 1.04);
    path(ctx, 'M194 108 Q220 92 277 73 Q253 88 200 111Z', paper);
    path(ctx, 'M198 111 Q226 96 276 77 M213 56 L227 50', null, paper, .65);
    path(ctx, 'M224 102 Q231 112 241 107 Q250 103 248 93Z', ink);
    path(ctx, 'M229 102 Q232 108 239 105', null, paper, 1);
    flecks(ctx, 196, 71, 54, 16, 110, paper, 15, .48);
  }

  function leaflet(ctx, x, y, tipX, tipY, breadth, p, seed) {
    const dx = tipX - x;
    const dy = tipY - y;
    const length = Math.hypot(dx, dy);
    const roll = random(seed);
    const segments = 27;
    function edge(t, side) {
      const turn = Math.sin(t * Math.PI);
      const center = Math.sin(t * Math.PI * 1.15) * breadth * .17;
      return center + side * breadth * Math.pow(Math.max(0, turn), .82) * (1 + side * .1 * Math.sin(t * 4));
    }
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(Math.atan2(dy, dx));
    const blade = new Path2D();
    blade.moveTo(0, 0);
    for (const side of [1, -1]) {
      for (let i = 1; i <= segments; i++) {
        const t = side === 1 ? i / segments : 1 - i / segments;
        const nick = (i % 2) * Math.sin(t * Math.PI) * (1 + roll() * 1.2);
        blade.lineTo(t * length, edge(t, side) - side * nick);
      }
    }
    blade.closePath();
    ctx.fillStyle = p.ink;
    ctx.fill(blade);
    clipped(ctx, blade, () => {
      path(ctx, 'M0 0 Q' + (length * .54) + ' ' + (breadth * .29) + ' ' + length + ' -.5 L' + (length * .47) + ' ' + (-breadth * 1.6) + 'Z', p.accent);
      path(ctx, 'M0 0 Q' + (length * .52) + ' ' + (breadth * .3) + ' ' + length + ' 0', null, p.paper, 1.3);
      for (const side of [1, -1]) {
        for (let j = 1; j < 18; j++) {
          const t = j / 20 + roll() * .016;
          const outer = Math.min(.98, t + .085 + .1 * Math.sin(t * Math.PI));
          const middle = Math.sin(t * Math.PI) * breadth * .15;
          const rim = edge(outer, side);
          const color = side === 1 ? p.paper : p.ink;
          path(ctx, 'M' + (t * length) + ' ' + middle + 'Q' + ((t + .06) * length) + ' ' + (rim * .64) + ' ' + (outer * length) + ' ' + rim, null, color, j % 3 ? .6 : .94);
        }
      }
      flecks(ctx, 0, -breadth, length, breadth * 2, 260, p.paper, seed + 62, .75);
    });
    ctx.restore();
  }

  function leaf(ctx, p) {
    path(ctx, 'M88 218 C132 183 153 156 199 130 Q244 104 282 65 M112 197 Q113 167 102 151 M149 160 Q166 160 186 164 M188 136 Q195 119 183 98 M214 119 Q239 122 251 122 M246 94 Q247 78 239 65 M263 80 Q281 80 296 73', null, p.ink, 2.3);
    path(ctx, 'M87 219 Q120 190 140 169', null, p.ink, 3.3);
    leaflet(ctx, 112, 184, 78, 95, 20, p, 48);
    leaflet(ctx, 142, 167, 241, 177, 21, p, 12);
    leaflet(ctx, 186, 139, 157, 47, 21, p, 34);
    leaflet(ctx, 214, 119, 305, 119, 19, p, 25);
    leaflet(ctx, 245, 95, 221, 33, 15, p, 51);
    leaflet(ctx, 264, 80, 330, 64, 14, p, 72);
    leaflet(ctx, 277, 69, 297, 22, 10, p, 22);
  }

  function crater(ctx, x, y, rx, ry, p, angle, seed) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.scale(rx, ry);
    path(ctx, 'M-1 -.07 Q-.89 -.75 -.33 -.91 Q.23 -1.14 .77 -.7 Q1.12 -.23 .94 .26 Q.69 .91 .04 1 Q-.62 1.05 -.91 .54 Q-1.09 .25 -1 -.07Z', p.ink);
    path(ctx, 'M-.91 .12 Q-.85 -.48 -.32 -.68 Q.31 -.91 .68 -.48 Q.97 -.14 .79 .29 Q.57 .82 -.12 .82 Q-.79 .82 -.91 .12Z', p.accent);
    path(ctx, 'M-.7 .27 Q-.61 -.29 -.18 -.47 Q.29 -.6 .66 -.35 Q.23 -.91 -.4 -.59 Q-.83 -.38 -.7 .27Z', p.ink);
    path(ctx, 'M-.59 .54 Q-.11 .94 .51 .55', null, p.paper, .073);
    flecks(ctx, -.6, -.15, 1.12, .65, 16, p.ink, seed, .045);
    ctx.restore();
  }

  function moonPlate(ctx, p) {
    const { paper, ink, accent } = p;
    const globe = new Path2D();
    globe.arc(200, 124, 92, 0, TAU);
    ctx.fillStyle = ink;
    ctx.fill(globe);
    clipped(ctx, globe, () => {
      const face = path(ctx, 'M180 28 C150 43 136 81 137 116 C136 158 150 197 183 218 Q270 230 303 143 Q306 58 226 30Z', paper);
      clipped(ctx, face, () => {
        path(ctx, 'M192 51 Q202 48 212 58 Q222 65 236 62 Q251 62 253 75 Q252 86 261 94 Q263 104 253 105 Q245 101 238 109 Q232 121 222 114 Q219 105 210 104 Q204 101 204 92 Q204 81 195 77 Q183 76 183 66 Q180 56 192 51Z M222 136 Q229 124 238 123 Q251 122 254 132 Q256 139 249 143 Q241 146 240 152 Q237 157 227 154 Q218 152 222 136Z', accent);
        const roll = random(821);
        for (let i = 0; i < 890; i++) {
          const x = 131 + roll() * 166;
          const y = 32 + roll() * 184;
          if (roll() > .3 + .6 * Math.abs(x - 210) / 100) continue;
          const len = roll() * 2.8 + .4;
          path(ctx, 'M' + x + ' ' + y + 'q' + (len * .4) + ' .9 ' + len + ' .1', null, ink, .45 + .21 * roll());
        }
        for (const [x, y, rx, ry, angle, seed] of [
          [154, 109, 9, 16, .25, 1], [174, 74, 7, 9, .47, 2], [169, 147, 13, 14, -.5, 3],
          [194, 175, 14, 10, .23, 4], [235, 181, 8, 6, -.15, 5], [269, 125, 6, 9, -.11, 6],
          [213, 126, 9, 9, -.13, 7], [186, 112, 4, 6, .4, 8], [202, 65, 5, 4, -.17, 9],
          [262, 87, 4, 7, -.52, 10], [182, 189, 4, 2.7, .42, 11], [237, 44, 4, 2, .44, 12]
        ]) crater(ctx, x, y, rx, ry, p, angle, seed);
        for (let i = 0; i < 20; i++) {
          const a = i * TAU / 20;
          const d = 19 + roll() * 19;
          const dx = Math.cos(a);
          const dy = Math.sin(a);
          path(ctx, 'M' + (194 + dx * 16) + ' ' + (175 + dy * 12) + 'l' + (dx * (d - 12)) + ' ' + (dy * (d - 12)), null, ink, .47);
        }
      });
      for (let i = 0; i < 9; i++) {
        const x = 168 - i * 4;
        path(ctx, 'M' + x + ' 31C' + (x - 54) + ' 86 ' + (x - 48) + ' 166 ' + (x + 6) + ' 213', null, paper, .64);
      }
      flecks(ctx, 106, 32, 185, 184, 1650, paper, 933, .84);
    });
    ctx.strokeStyle = ink;
    ctx.lineWidth = 1.8;
    ctx.stroke(globe);
    for (const [x, y, size] of [[78, 84, 7], [313, 79, 4.6], [322, 157, 7], [88, 166, 4], [290, 201, 3]]) {
      star(ctx, x, y, size, ink);
    }
    for (const [x, y] of [[96, 62], [69, 103], [308, 95], [329, 147], [303, 183], [98, 177], [122, 211]]) disc(ctx, x, y, .95, ink);
  }

  function swallow(ctx, p, x, y, scale, angle) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.scale(scale, scale);
    const { ink, paper, accent } = p;
    path(ctx, 'M-10 -7 Q-32 -35 -54 -65 Q-72 -86 -94 -93 Q-83 -69 -74 -45 L-69 -42 L-68 -33 L-62 -30 L-61 -22 L-53 -17 Q-40 -1 -22 9Z', ink);
    path(ctx, 'M-16 -5 Q-42 -39 -80 -80 M-24 -6 Q-49 -34 -70 -58 M-34 -7 Q-52 -22 -65 -39 M-46 -12 L-60 -25', null, paper, 1);
    path(ctx, 'M-18 -1 C-16 -26 -10 -44 6 -63 Q26 -86 65 -106 Q48 -83 39 -67 Q34 -57 29 -49 Q20 -34 16 -16 L10 -3Z', ink);
    for (const cut of [
      'M53 -96 Q25 -72 8 -41', 'M39 -84 Q13 -62 2 -36',
      'M26 -73 Q8 -59 -4 -34', 'M10 -58 Q-3 -46 -10 -28',
      'M28 -55 Q16 -39 12 -26', 'M18 -49 Q10 -38 8 -30'
    ]) path(ctx, cut, null, paper, .95);
    path(ctx, 'M-20 3 Q-27 14 -55 39 Q-78 59 -103 65 Q-76 63 -46 48 L-33 42 Q-59 67 -70 86 Q-49 69 -28 56 Q-9 46 3 34 Q12 27 20 20 Q30 17 34 10 Q38 6 42 5 L57 1 L44 -2 Q40 -11 30 -11 Q22 -12 15 -6 Q-2 -9 -20 3Z', ink);
    path(ctx, 'M-39 48 Q-13 22 9 9 Q22 2 32 5 Q31 12 23 17 Q9 21 1 31 Q-18 41 -39 48Z', paper);
    path(ctx, 'M12 8 Q24 0 35 2 Q38 3 43 3 Q35 7 32 12 Q26 15 23 16 Q23 10 12 8Z', accent);
    path(ctx, 'M-50 48 Q-28 29 -6 16 M-56 71 Q-40 54 -24 47 M14 -2 Q22 -8 30 -7', null, paper, .9);
    disc(ctx, 36, -3.5, 1.45, paper);
    const roll = random(73);
    for (let i = 0; i < 38; i++) {
      const t = roll();
      const x = -24 + t * 35;
      const y = 33 - 22 * t + roll() * 2;
      path(ctx, 'M' + x + ' ' + y + 'l3.1 -1.8', null, ink, .55);
    }
    ctx.restore();
  }

  function flight(ctx, p) {
    disc(ctx, 270, 86, 36, p.accent);
    const disk = new Path2D();
    disk.arc(270, 86, 36, 0, TAU);
    clipped(ctx, disk, () => flecks(ctx, 234, 50, 72, 72, 700, p.paper, 983, .72));
    swallow(ctx, p, 179, 139, 1.03, .17);
    swallow(ctx, p, 282, 95, .43, -.1);
    swallow(ctx, p, 323, 145, .31, .27);
    for (const line of ['M84 201 Q111 190 121 181', 'M73 203 Q87 198 96 192', 'M209 164 Q226 154 237 141']) {
      path(ctx, line, null, p.ink, .88);
    }
  }

  function capsule(ctx, p, x, y, scale, angle, opened) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.scale(scale, scale);
    const { ink, paper, accent } = p;
    path(ctx, 'M-7 42 Q-12 69 -7 93 Q-4 118 -12 144 L-5 144 Q4 117 0 91 Q-4 67 1 44Z', ink);
    path(ctx, 'M-4 52 Q-8 82 -3 102 M-7 133 Q-3 123 -4 110', null, paper, .9);
    const pod = path(ctx, 'M-28 -29 Q-32 -22 -36 -7 Q-44 17 -33 32 Q-23 44 -12 49 Q-8 52 -9 57 Q-1 61 5 55 Q6 48 14 45 Q36 37 39 17 Q42 -5 29 -30Z', ink);
    clipped(ctx, pod, () => {
      path(ctx, 'M-24 -29 Q-38 4 -31 21 Q-24 37 -9 42 Q-12 32 -15 25 Q-24 12 -17 -5 Q-14 -22 -7 -30Z', accent);
      for (let i = 0; i < 13; i++) {
        const x = -29 + i * 4.6;
        const bulge = (x / 28) * 13;
        path(ctx, 'M' + x + ' -28Q' + (x + bulge) + ' 2 ' + (x * 1.13) + ' 19 Q' + (x * .9) + ' 32 ' + (x * .34) + ' 45', null, paper, i % 4 ? .65 : 1.3);
      }
      flecks(ctx, -37, -28, 74, 80, 860, paper, 86, .85);
    });
    if (opened) {
      const hollow = path(ctx, 'M5 -26 Q18 -18 24 -1 Q31 19 16 33 Q8 39 0 43 Q6 23 1 4 Q-3 -10 5 -26Z', accent, paper, 1.5);
      clipped(ctx, hollow, () => {
        const roll = random(173);
        for (let i = 0; i < 220; i++) {
          const x = -2 + roll() * 32;
          const y = -24 + roll() * 65;
          ellipse(ctx, x, y, .9 + roll() * 1.25, .7 + roll(), ink, -roll());
        }
      });
      path(ctx, 'M5 -24 Q10 -8 14 6 Q17 22 1 40', null, paper, 1.8);
    }
    // The scalloped stigmatic disk is the identifying profile of a poppy capsule.
    path(ctx, 'M-31 -30 Q-36 -32 -36 -35 L-23 -36 L-27 -44 L-13 -40 L-13 -49 L-3 -42 L3 -49 L9 -40 L18 -45 L20 -37 L32 -38 L29 -31 L35 -28 Q19 -23 -1 -24 Q-20 -23 -31 -30Z', ink);
    for (const [x, y] of [[-31, -34], [-23, -41], [-12, -46], [1, -46], [16, -42], [27, -36], [31, -29]]) {
      path(ctx, 'M1 -32 Q' + (x * .46) + ' -32 ' + x + ' ' + y, null, paper, .95);
    }
    path(ctx, 'M-27 -25 Q-11 -20 4 -22 Q20 -21 29 -25 M-10 49 Q-4 54 4 49', null, paper, 1.1);
    for (let i = 0; i < 8; i++) ellipse(ctx, -24 + i * 6.8, -23 + Math.sin(i * .46) * 2, 1.7, 1, paper);
    ctx.restore();
  }

  function seed(ctx, p) {
    ctx.save();
    const box = new Path2D();
    box.rect(40, 16, 320, 211);
    ctx.clip(box);
    capsule(ctx, p, 246, 123, .83, .44, false);
    capsule(ctx, p, 170, 83, 1.24, -.24, true);
    path(ctx, 'M189 217 Q209 197 209 165 Q218 185 200 208 Q207 202 224 194 Q219 207 196 215Z', p.ink);
    path(ctx, 'M196 214 Q207 205 215 200', null, p.paper, .85);
    ctx.restore();
    for (const [x, y, a] of [[117, 128, -.6], [106, 141, -.8], [108, 150, .2], [96, 160, -.3], [102, 172, .5], [91, 181, -.9]]) {
      ellipse(ctx, x, y, 2.7, 1.9, p.ink, a);
      ellipse(ctx, x - .6, y - .4, .83, .47, p.paper, a);
    }
  }

  const motifs = { moth, window: windowPlate, lamp, leaf, moon: moonPlate, flight, seed };

  function luminance(hex) {
    if (!/^#[\da-f]{3}(?:[\da-f]{3})?$/i.test(hex)) return null;
    let digits = hex.slice(1);
    if (digits.length === 3) digits = digits.split('').map(value => value + value).join('');
    const [r, g, b] = digits.match(/../g).map(value => {
      const component = parseInt(value, 16) / 255;
      return component <= .04045 ? component / 12.92 : ((component + .055) / 1.055) ** 2.4;
    });
    return .2126 * r + .7152 * g + .0722 * b;
  }

  function draw(ctx, motif, palette) {
    if (!Object.hasOwn(motifs, motif)) return;
    const p = { ...palette };
    if (p.light) {
      // Preserve readable cut-lines on reverse-ink editions.
      const inkLuminance = luminance(p.ink);
      const lightLuminance = luminance(p.light);
      if (inkLuminance !== null && lightLuminance !== null &&
        (Math.max(inkLuminance, lightLuminance) + .05) / (Math.min(inkLuminance, lightLuminance) + .05) >= 3.5) {
        p.paper = p.light;
      }
    }
    ctx.save();
    try {
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      motifs[motif](ctx, p);
    } finally {
      ctx.restore();
    }
  }

  window.FoldPlates = Object.freeze({ draw });
})();
