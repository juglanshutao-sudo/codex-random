/* Original three-colour relief cuts. All coordinates refer to a 160 × 100 block. */
(() => {
  "use strict";

  const path = (d, colour) => `<path fill="${colour}" d="${d}"/>`;
  const lines = (d, colour, width = 1) =>
    `<path fill="none" stroke="${colour}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" d="${d}"/>`;
  const oval = (x, y, rx, ry, colour) =>
    `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${colour}"/>`;
  const n = value => Number(value.toFixed(2));
  const point = (x, y) => `${n(x)},${n(y)}`;

  function limpet({ ink, accent, paper }) {
    let art = path("M4 83 12 77 25 74 42 75 61 71 88 75 115 69 139 71 151 77 136 78 145 81 137 84 112 83 94 88 62 88 41 93 24 92 36 87 13 88Z", accent) +
      path("M12 82l17-4 19 .5-18 1Z M32 85l27-3-11 2.5Z M70 85l22-3-9 3Z M117 78l18-4-10 3.7Z M119 81l10-1-4 1.6Z", paper) +
      path("M15 63C25 54 43 35 55 21q6-8 13-7c11 2 24 15 37 23l25 14 8 6 5 3-3 5 1 3-8 3-2 3-9 1-5 3-9 0-6 3-10-1-7 2-8-1-7 1-8-2-7 1-7-3-8 0-5-3-8-1-5-3-7-1-4-3-4-.5Z", ink);
    const peak = [64, 17];
    // Each fluted rib widens from the low, off-centre apex to the irregular lip.
    for (let rib = 0; rib < 25; rib++) {
      const angle = (rib + .4) / 25 * Math.PI;
      const ex = 78 + 61 * Math.cos(angle);
      const ey = 58 + 19 * Math.sin(angle);
      const dx = ex - peak[0], dy = ey - peak[1];
      const start = .06 + .065 * (1 + Math.sin(rib * 2.5));
      const sx = peak[0] + dx * start, sy = peak[1] + dy * start;
      const width = (1.05 + .85 * Math.sin(angle)) * (rib % 4 === 1 ? 1.7 : 1);
      const bend = 4 * Math.sin(angle - .7);
      const mx = peak[0] + dx * .47 + bend, my = peak[1] + dy * .45;
      art += path(`M${point(sx,sy)}Q${point(mx,my)} ${point(ex,ey)}l${point(-width,-.1)}Q${point(mx-.7,my+1.4)} ${point(sx,sy)}Z`, rib % 5 === 2 ? accent : paper);
      if (rib % 3 !== 0) {
        const x = peak[0] + dx * .83 + bend * .3, y = peak[1] + dy * .83;
        art += lines(`M${point(x+1.1,y-.3)}l${point(dx*.11,dy*.11)}`, paper, .65);
      }
    }
    return art + path("M19 65q21 15 57 15 33 2 61-14-21 17-54 17-42 2-64-18Z", ink) +
      lines("M25 68q6 4 11 5m3 1.4 10 2.4m4 1 6 1m5 .7 7 .6m4 .4 10 .1m9-1 8-1m7-1 6-1.7m5-1.8 6-1.9", paper, .85) +
      path("M52 22q6-10 13-9 5-1 11 5l-10-3-5 2Z", ink) +
      lines("M8 92l8-1m34 4 8-1m47-4 10-2m12-3 8-.5m11-4 6-.8", ink, .85);
  }

  function star({ ink, accent, paper }) {
    const shape = "M99 6C102 4 101 10 99 16L94 34Q93 39 101 38L143 33Q151 32 147 36L116 52Q104 57 105 62L114 88Q115 94 110 91L84 71Q80 68 76 71L54 88Q48 92 50 86L60 61Q62 56 56 53L17 31Q12 27 20 28L64 37Q69 38 73 33Z";
    let art = lines("M9 64q9-1 20 .3m4 .5 9 .4 M22 68q9 1 16 .6 M119 75q12 1 25-1m-18 4q9 1 16-.7 M6 44l6 .6m123-19 8-.8", ink, .75) +
      `<g transform="translate(2 2)">${path(shape,accent)}</g>` + path(shape, ink);
    const arms = [[99,8,8.2],[146,34,8.1],[112,89,8.8],[52,87,7.4],[17,29,8.7]];
    for (const [tx,ty,half] of arms) {
      const dx = tx-80, dy = ty-51, len = Math.hypot(dx,dy);
      const px = -dy/len, py = dx/len;
      const local = (t, o) => point(80+dx*t+px*o, 51+dy*t+py*o);
      art += path(`M${local(.10,-half*.83)}Q${local(.46,-half*.64)} ${local(.95,0)}Q${local(.50,-half*.41)} ${local(.18,-half*.55)}Z`, paper);
      for (let j=0; j<9; j++) {
        const t = .16 + .088*j;
        const w = (1-t)*half;
        const size = (1-.47*t)*1.6;
        art += path(`M${local(t-.022,0)}l0 0 L${local(t,-size)} ${local(t+.031,0)} ${local(t,size*.84)}Z`, j%4 === 0 ? accent : paper);
        if (j<7) {
          art += path(`M${local(t,w*.46)}Q${local(t+.018,w*.68)} ${local(t+.055,w*.64)}L${local(t+.036,w*.83)}Q${local(t+.006,w*.91)} ${local(t,w*.46)}Z`, paper);
        }
      }
    }
    art += path("M73 48l4-3 4 1 4-1 4 4-2 3 0 3-5 2-4-2-4 0Z", accent);
    for (const [x,y] of [[78,48],[83,48],[80,52],[85,52],[76,51],[82,55]]) art += oval(x,y,1,.8,paper);
    return art;
  }

  function jelly({ ink, accent, paper }) {
    let art = lines("M16 60q-2 3-1 5m3-1q-.2 2 .8 3 M124 16q5-3 9-3m-5 5q4-2 8-1 M136 59q6-1 10-4 M10 51l3-2", ink, .8);
    art += lines("M29 46c-9 13-8 22 3 27s15 7 13 14 M34 45c-10 22 2 21 12 31s-5 15 8 21 M40 48c-3 17 8 15 17 27s2 18 18 21 M53 48c2 15 10 20 23 23 13 4 16 16 24 19 M65 47c8 20 14 17 34 24s13 14 34 14 M80 42c8 20 21 10 37 17 11 5 13 15 26 11 M88 40c12 13 20 8 30 12s14 7 21 4", ink, 1.15);
    art += path("M40 44c-4 10 1 16 3 17l2-2 1 5 4 0 2 5 7-1 0 4 5-1 4 5 5-2 3 4 4 0 2 5 5 1 2 4 5 1c-9-7-8-14-16-18l-6-4-6-1-3-4-4-2-2-5-4-3-1-7Z M58 43c3 14 13 21 23 22l6 3 5-1 7 5 4-1 6 5 5-1 3 4 6-.2 7 4-5-6-5-1-4-5-6-.7-6-5-7-.7-4-4-7-.7-3-4-6-.9-1-4-5-2-2-8Z", accent);
    art += lines("M44 50q.5 7 4 10m3 4 3 2m4 2 4 2m8 2 4 2m6 3 3 3 M64 49q2 5 8 9m5 2 6 2m7 1 6 2m8 4 4 2", paper,.9);
    const bell = "M22 47C19 37 23 26 34 18 47 8 65 5 77 7 88 9 97 17 101 27l2 9q-1 4-4 3l-3-2-3 5-4-2-5 4-4-2-5 4-4-2-5 4-4-2-5 4-5-2-6 3-4-2-5 3-4-3-3 2-3-3Z";
    art += path(bell,ink) +
      path("M25 42C24 24 45 11 66 10 43 15 33 24 25 42Z M30 43q3-21 24-28-16 10-20 26Z M37 40q4-18 19-25-11 10-16 24Z M45 37q4-13 13-19-6 8-10 18Z M56 33q1-10 6-16-3 8-3 14Z M72 13q12 3 17 13-8-8-17-10Z M78 12q13 2 19 15-9-10-19-13Z", paper) +
      path("M22 44c18-5 27-5 42-10s28-10 37-4l1 4c-10-6-23-1-37 4S38 43 23 48Z", accent) +
      lines("M25 48q10-4 20-5m4-1 8-2m4-1 8-3m5-1.9 9-2.6m4-1 7-.8m3 .1 3.5.8", paper,1);
    return art +
      lines("M27 44l1 4m5-5.5.9 3.2m5-4.1 1 3.3m5.2-4.6 1 3.1m5-4.2.9 2.7m6.1-5.1.9 3.9m5.6-5.6 1.2 3.4m5.8-6.3 1.1 3.7m5.2-5.8 1.4 3.7m5.9-5 1.1 3.4m5.5-3.8 1.6 3.6m5.3-2.4 1.6 3.2", ink,1.25);
  }

  function kelp({ ink, accent, paper }) {
    let art = path("M9 90l10-4 17-.8 13-5 15 2.6 6 5-11 1-5 4-13 0-9 3-17-1 7-3Z",accent) +
      lines("M25 92l9-2m2-1 9-2m3-1 6-.3 M70 94l11-1m6-1 6-1",ink,.8);
    // Stipes bend together in the current and separate towards the light.
    art += path("M37 90q12-12 16-29 2-8 0-18 8 15 .4 32 13-13 22-29-2 15-19 34 20-11 32-24-9 17-32 28 18-2 30-9-11 11-28 13l-10 2 14 1-16 1-9 3 5-4-12 2Z",ink);
    const blades = [
      ["M49 75C43 69 40 60 41 53c1-7-1-10-5-13-8-7-14-7-18-17 6 5 14 4 21 9 4 3 6 9 10 11-4-8-4-15-3-21 2 5 6 8 10 11 9 11 2 21-1 29Z",
       "M49 68q5-15 1-22-3-7-9-12 10 4 13 13 1 9-5 21Z M41 43q-4-6-12-10 8 2 13 7Z",ink],
      ["M53 69c6-16 7-23 6-34-1-9 2-16 11-22 4-2 7-6 8-10 2 6 1 12-3 17 5-2 10-4 15-3-3 3-8 6-10 10-3 5-2 9-5 13-4 8-13 12-15 19Z",
       "M58 58q2-10 10-23c3-5 5-11 5-16-2 3-4 7-4 12-4 5-8 9-11 27Z M62 31q.4-9 8-14-6 6-8 14Z",accent],
      ["M63 69c10-15 12-30 25-38 9-5 15-2 21-9 7-8 19-8 27-6-7 2-14 5-17 9-5 9-9 15-18 18-4 2-12 1-17 7 6-2 9-1 15-2-5 7-15 8-20 12Z",
       "M68 65c9-14 17-23 29-28 9-3 16-7 21-14-4 8-10 13-19 17S78 52 68 65Z M86 38l13-6-8 5Z",ink],
      ["M69 79c10-8 21-17 34-18 15-1 21 2 31-4 6-4 15-6 20-4-8 3-12 8-17 12-6 4-14 4-21 5 4 1 9 2 13 1-7 7-18 4-25 3-13-2-20 .7-35 5Z",
       "M77 76q17-11 38-10 13 1 24-6-9 9-23 8-18-1-39 8Z",ink],
      ["M56 83c10-2 21-2 27 2 6 5 15 4 26 1-10 8-17 13-29 7-9-5-16-7-24-6Z",
       "M64 85q11-1 19 5 6 4 13 2-7 4-14 .5-9-6-18-7.5Z",accent]
    ];
    for (const [shape, cut, colour] of blades) art += path(shape,colour) + path(cut,paper);
    return art +
      lines("M23 25q-3-2-5-6m68-10 2-3m48 16 5-2m3-1 4-1m-31 63 3.5-1.2M7 77q5 1 9 0",ink,.8);
  }

  function crab({ ink, accent, paper }) {
    function flank() {
      return path("M58 54 42 53 28 45 12 49 21 44 28 42 45 48 58 47Z M57 58 37 61 23 55 8 64 13 58 23 51 39 55 56 52Z M58 63 40 70 25 65 13 78 18 68 25 61 41 64 55 56Z M60 66 46 79 33 77 22 90 27 80 32 73 44 73 56 60Z",ink) +
        lines("M33 47l9 4m-17 3 11 3m-8 7 10 3m-4 9 8 .6 M18 57l3-2m-1 15 3-4m7 13 2-2.5",paper,.8) +
        path("M57 52C45 54 34 50 33 44l2-10 8-2-2 10 13 2Z",ink) +
        path("M37 44q-8-1-13-8-5-8-3-18 1-6 4-9-.3 10 4 13l1-3 3 4 1-5 3 4 3-3q2 4 .4 7 6-4 8-13 3 7 0 15-3 9-8 14Z",ink) +
        path("M24 18q-1 9 4 15 5 5 8 6l-2 2q-12-6-10-23Z M44 29l3-6q0 6-4 10Z",accent) +
        lines("M23 24q.7 7 3 9m4 2 3 2m2 6q3 4 8 5m2 1 4 .1",paper,.9);
    }
    let art = flank() + `<g transform="translate(162 8) scale(-1 .90)">${flank()}</g>`;
    art += path("M51 48l1-6 5 .6 3-6 6 1 4-5 5 2 5-3 5 3 5-2 4 4 7-.1 2 4 6 1 1 4 4 2-1 4 3 2-3 3 2 2q-4 9-14 15c-12 7-33 5-43-3-8-6-13-14-13-18l4-.3-3-4Z",ink);
    art += path("M52 48q8-8 17-9 5-1 8 .8-11 1-18 8l5-1-5 4 4 1-8 7-2-4 2-4Z M109 49q-5-8-16-10 9 0 15 5Z M64 67q14 7 28 4l9-3q-7 8-20 7-11 0-17-8Z",accent);
    art += path("M57 47q6-7 14-8-6 3-9 6Z M70 45q6-5 13-4l3 1-5 1-3-.5Z M92 42q8 1 12 6l-7-4Z M58 56l4-3-2 3Z M64 59q6 7 13 8-9-.4-13-6Z M82 68q10 0 18-5-6 7-18 6Z M103 56l4-3-2 4Z",paper);
    // Paired eye stalks sit above the serrated front of the carapace.
    for (const [x,y] of [[66,33],[96,34]]) {
      art += lines(`M${x+1} ${y+6}l-1-5`,ink,3);
      art += oval(x,y,3,2.8,ink) + oval(x-.8,y-.7,.8,.7,paper);
    }
    for (const [x,y] of [[62,50],[65,48],[68,47],[93,49],[96,50],[100,50],[68,58],[71,60],[74,61],[89,59],[92,58],[96,56],[76,48],[81,47],[86,49]]) {
      art += path(`M${x} ${y}l2.3-.8-1.2 1.7-1 .2Z`,paper);
    }
    return art + lines("M9 86l6.5-.8m29 3.4q8-1.5 13-1m47 .6 12 .8m22-4 7-1m3 0 4-.5",ink,.8);
  }

  function anemone({ ink, accent, paper }) {
    let art = path("M10 87q13-6 26-5l16-5 24 3 13-4 22 2 21-4 14 5-11 3 9 .3-15 5-26-.6-20 6-21-2-15 2-12-3-21 1 9-3Z",accent) +
      path("M23 86l13-2 12 .5-15 2Z M89 86l18-3 12 .5-16 2Z M126 79l8-.9-4 1.8Z",paper);
    art += path("M47 49C48 61 58 73 54 80q-2 5-8 6 11 2 18-1 7 6 18 2 9 2 16-4l10-2q-8-2-7-9l7-24Z",ink) +
      path("M55 61q7 12 6 20-4 4-9 5 5-3 5-7 1-6-2-18Z M64 63q7 10 8 20-4-4-5-12Z M80 64q2 11 0 20l-2-2 .5-12Z M96 59q-6 12-6 21l2 3q-.5-10 4-24Z",paper);
    // Two crowns of tapering tentacles surround the oral disc. Each curls independently.
    function tentacle(theta, reach, curl, front, index) {
      const dx=Math.cos(theta), dy=Math.sin(theta);
      const bx=80+dx*(front?31:26), by=47+dy*(front?10:7);
      const tx=80+dx*reach+curl*.3, ty=46+dy*(front?23:32)-(front?0:6);
      const bendX=tx-dx*11-dy*curl, bendY=ty-dy*7+dx*curl+6;
      const tipX=tx+dx*4+dy*curl*.55, tipY=ty+(front?-7:-4)+dx*curl*.4;
      const spine=[]; const left=[]; const right=[];
      // Offset the curved centreline along its own normal to keep the tentacle fleshy at every angle.
      for (let j=0;j<=14;j++) {
        const t=j/14, u=1-t;
        const x=u*u*u*bx+3*u*u*t*(bx+dx*8)+3*u*t*t*bendX+t*t*t*tipX;
        const y=u*u*u*by+3*u*u*t*(by+dy*6)+3*u*t*t*bendY+t*t*t*tipY;
        const vx=3*u*u*dx*8+6*u*t*(bendX-bx-dx*8)+3*t*t*(tipX-bendX);
        const vy=3*u*u*dy*6+6*u*t*(bendY-by-dy*6)+3*t*t*(tipY-bendY);
        const speed=Math.hypot(vx,vy)||1, r=(front?3.25:2.65)*(1-.80*t);
        const nx=-vy/speed, ny=vx/speed;
        left.push(point(x+nx*r,y+ny*r));
        right.push(point(x-nx*r,y-ny*r));
        if (j>1 && j<11) spine.push(point(x+nx*r*.38,y+ny*r*.38));
      }
      const colour=index%5===2 ? accent : ink;
      return path(`M${left.join("L")}Q${point(tipX*1.001,tipY-.8)} ${right.reverse().join("L")}Z`,colour) +
        lines(`M${spine.join("L")}`,paper,.75);
    }
    for (let i=0;i<22;i++) {
      const a=Math.PI+i*Math.PI*2/22;
      art += tentacle(a,47+7*Math.sin(i*1.62)+5*Math.cos(i*2.9),12*Math.sin(i*2.4),false,i);
    }
    art += path("M40 46c12-9 26-13 39-12 19-2 33 2 41 12-5 11-21 19-39 20-14 1-32-4-41-15Z",ink) +
      path("M46 47c12-9 27-12 42-11 11 0 21 4 26 9-8 10-20 16-36 16-14 0-25-4-32-11Z",accent);
    for (let i=0;i<22;i++) {
      const angle=i*Math.PI*2/22;
      const dx=Math.cos(angle),dy=Math.sin(angle);
      art += path(`M${point(81+13*dx,47+5*dy)}Q${point(81+21*dx+dy,47+9*dy)} ${point(81+31*dx,47+11*dy)}Q${point(81+21*dx-dy,47+9*dy+1)} ${point(81+13*dx,47+5*dy)}Z`,paper);
    }
    art += path("M67 48q10-8 24-5l6 3q-14 7-30 2Z",ink) +
      path("M72 47q9-4 18-3-10 2-15 4Z",paper);
    for (let i=0;i<10;i++) {
      const angle=.05+i*.337;
      art += tentacle(angle,48+6*Math.sin(i*1.5),12*Math.cos(i*2),true,i+10);
    }
    return art;
  }

  const blocks = { limpet, star, jelly, kelp, crab, anemone };
  globalThis.TideArt = Object.freeze({
    draw(name, colours) {
      return Object.hasOwn(blocks, name) ? blocks[name](colours) : "";
    }
  });
})();
