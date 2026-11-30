/* Eight engraved route labels, printed in spot colours on the same stamp stock. */
(() => {
  'use strict';

  const stock = '#f4e6c5';
  const light = '#ffefcc';
  const path = (d, fill) => `<path d="${d}" fill="${fill}"/>`;
  const line = (d, stroke, width = 1) => `<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const circle = (x, y, r, fill) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  const rect = (x, y, w, h, colour) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${colour}"/>`;
  const series = (count, fn) => Array.from({length: count}, (_, i) => fn(i)).join('');

  // Each arc is a real indentation in the paper, so the page shows through the holes.
  const paperEdge = 'M3.5 3.5h3' + 'a2.35 2.35 0 0 0 4.7 0h3.3'.repeat(16) +
    'H136.5v4' + 'a2.35 2.35 0 0 0 0 4.7v3.3'.repeat(12) +
    'V108.5h-3' + 'a2.35 2.35 0 0 0 -4.7 0h-3.3'.repeat(16) +
    'H3.5v-4' + 'a2.35 2.35 0 0 0 0 -4.7v-3.3'.repeat(12) + 'Z';

  function sunburst(x, y, inner, outer, count, colour) {
    return series(count, i => {
      const a = (i / count) * Math.PI * 2;
      const point = r => `${(x + Math.cos(a) * r).toFixed(2)} ${(y + Math.sin(a) * r).toFixed(2)}`;
      return line(`M${point(inner)}L${point(outer)}`, colour, 0.55);
    });
  }

  function alpine() {
    const red = '#c34328', russet = '#903923', tangerine = '#e99e61';
    return rect(0, 0, 120, 74, red) + sunburst(83, 23, 17.5, 50, 53, tangerine) +
      circle(83, 23, 15.5, light) +
      path('M-5 62L14 50l9 1 20-17 8 2 18-15 12 12 5-4 35 27v19H-5Z', tangerine) +
      path('M-3 68L18 54l10 2 23-23 9 4 10-14 18 24 10-6 27 22v13H-3Z', russet) +
      path('M14 61l13-5 24-23-8 13-3-1-8 11-3 1-5 5Zm32-8 14-16 10-14-6 17-3-2-7 11-2-1Zm29-17 13 11 10-6-5 6-5 4Z', light) +
      path('M-3 70l17-8 15 3 19-6 11-5 12 1 17-6 9 1 24-7 2 32H-3Z', red) +
      line('M1 69l18-5m4 3 8-2m7 0 17-7m7 0 8-2m4 0 12-4m9 1 21-7', tangerine, 1.1) +
      path('M53 75l21-8-11-1 14-6 14-4-10 5-7 4 15 1-18 8Z', light) +
      line('M4 44l17-7m-6 7 13-7m-19 0 16-6m66 31 9-3m0-2 13-3m-12 9 15-5m-85 14 10-4m-3 5 11-5', tangerine, .75);
  }

  function lighthouse() {
    const blue = '#235c66', ink = '#183f4b', mist = '#a6c8b2', signal = '#d4653d';
    return rect(0, 0, 120, 74, blue) +
      path('M82 24L-2 10v31Z', light) + path('M86 24l38-11v21Z', mist) +
      line('M3 13l66 10M4 38l63-12m40-5 14-5', mist, .7) +
      circle(15, 53, 7, mist) + rect(0, 54, 120, 20, ink) +
      series(4, i => line(`M0 ${57+i*4}q9 -2 17 0t18 0t18 0t18 0`, mist, .65)) +
      path('M29 75l16-8 9 1 9-8 24-2 16-8 20-4v29Z', ink) +
      path('M68 60l7-31h12l5 29-8 3Z', light) + path('M74 36h14l1 6H72Z', signal) +
      path('M70.5 49l19-5 1 6-22 5Z', signal) +
      path('M86 30l2-1 5 29-8 3 3-4Z', mist) +
      rect(74, 27, 15, 3, ink) + rect(76, 18, 10.5, 9, light) +
      line('M77 18v9m4-9v9m4-9v9M73 26h17m-17-3v5m17-5v5', ink, 1.3) +
      path('M73 18.4l8.4-7 8.4 7Z', signal) + line('M81.5 10v-3', ink, 1.3) +
      path('M78 59v-5a2 2 0 0 1 4 0v5Z', ink) +
      line('M43 72l12-3m4-1 9-5m3 1 5-1m7 1 9-4m6 0 15-8m-6 9 9-5m-20 12 7-3', mist, .9) +
      line('M22 45q3-2 5 1 1-3 4-3m5 5q2-1 4 1 1-2 3-2', ink, 1.2);
  }

  function viaduct() {
    const sky = '#e8b34e', oak = '#89572e', forest = '#315246', hill = '#c48243';
    return rect(0, 0, 120, 74, sky) + circle(95, 16, 10.5, light) +
      path('M-2 38l21-18 10 5 12-12 29 28 20-15 7 3 26-17v50H-2Z', hill) +
      line('M2 36l17-13 8 5m8-6 6-6 9 11m44 7 19-12', light, .9) +
      path('M-2 34l14-7 14 5 20-7 23 17 24-8 28-13v55H-2Z', forest) +
      path('M-2 57l17-4 18 6 16-2 20 4 17-8 37-5v28H-2Z', oak) +
      path('M17 75l35-13 20-1 24-6-19 8-20 2-22 10Z', sky) +
      path('M-4 26L124 40v21l-8-1c-2-18-17-22-17-1v4l-7 1v-7c0-20-20-24-20-2v10l-8 1V53c0-23-22-25-22-2v17l-9 2V49c0-22-22-28-22-4v23L1 70V38Z', light) +
      path('M-2 25l125 14v3L-2 28Z', oak) +
      line('M-2 23l125 14', forest, 1.2) +
      series(20, i => line(`M${i*6.3} ${23+i*.70}v2.8`, forest, .9)) +
      line('M4 40v21m1.7-23v18m30-4v13m2-18v11m27.8-2v8m2-12v8m25.7-3v4m2-6v6', hill, .75) +
      path('M32 24l1-5 7 .8-.5 5Zm9 1 .5-5 8 .8-.4 5Zm9 1 .6-5 6.2.7 3 4.1-1 1.1Z', forest);
  }

  function relay() {
    const blue = '#496f9a', dark = '#273d5b', pale = '#bfcac1', coral = '#d98557';
    return rect(0, 0, 120, 74, blue) + circle(99, 16, 8, coral) +
      line('M4 22h14m-8 3h8m83 15h13m-8 3h9', pale, .65) +
      path('M-4 62l21-13 19 8 11-4 20 5 21-10 9 2 26-10v35H-4Z', pale) +
      path('M-3 72l18-12 17 4 17-7 19 4 16-6 13 1 27-8v27H-3Z', dark) +
      path('M24 20c4 22 18 36 37 35 14-1 24-11 30-25Z', dark) +
      path('M24 20c10 14 26 22 43 20 12-1 19-5 24-10Z', light) +
      line('M25 20l65 10', coral, 2) +
      path('M53 52l4 7-13 12h25l-8-15 3-3Zm4 11 3 5h-8Z', light) +
      line('M28 25q16 21 34 22m-27-16q12 19 27 21m-12-13q9 11 17 12m-7-10 10 9m0-11 5 7', pale, .85) +
      line('M31 21.5l28-10 24 17m-24-17 5 12', light, 1.3) + circle(59, 10.5, 2.2, coral) +
      line('M51 8q6-7 14-3m-18 0q8-9 20-5', light, .85) +
      line('M2 71l11-7m56 8 12-5m9 0 20-9m-5 6 9-4', pale, .8);
  }

  function orbital() {
    const dark = '#303f56', blue = '#627c92', amber = '#d9a748';
    return rect(0, 0, 120, 74, dark) +
      series(22, i => circle((i * 47 + 5) % 119, (i * 23 + 2) % 66, i % 4 ? .55 : .95, light)) +
      path('M-7 83C13 46 44 38 67 43S110 62 130 82Z', blue) +
      path('M-6 83C24 47 67 35 108 65 75 45 38 45 10 80Z', light) +
      line('M12 74q39-33 79-17M24 75q37-27 72-13m-51 8q25-12 48-6m-37 8q17-6 30-5', dark, .8) +
      `<ellipse cx="61" cy="35" rx="56" ry="16" transform="rotate(-25 61 35)" fill="none" stroke="${amber}" stroke-width="1.15"/>` +
      `<g transform="translate(70 30) rotate(-29)">` +
      path('M-12-4l-19-2-2 10 20 1Zm23-1 20 1-2 10-19-2Z', amber) +
      line('M-24-4l-2 8m7-7-2 8m-11-5 19 2m31-5-2 8m8-7-2 8M12 0l17 2', dark, .8) +
      line('M-14 0h30', light, 1.8) + path('M-7-7l10-2 5 5-2 11-10 2-5-5Z', light) +
      path('M3-9l5 5-2 11-5-5Z', blue) + path('M-6 7l8-3-1 5-6 2Z', amber) +
      line('M0-8v-5m-4-1q4 5 8 0', light, 1.2) + '</g>' +
      line('M19 15v4m-2-2h4m82 23v5m-2.5-2.5h5', light, .8);
  }

  function observatory() {
    const green = '#3c705e', dark = '#254e4a', sage = '#91b18a', ochre = '#d89c59';
    return rect(0, 0, 120, 74, green) +
      series(19, i => circle((i * 37 + 6) % 119, (i * 19 + 3) % 40, i % 4 === 0 ? 1 : .55, light)) +
      path('M20 11a9 9 0 1 0 9 13c-8 2-13-5-9-13Z', light) +
      path('M-9 65l25-12 20 3 28-18 9 4 20-13 32 22v23H-9Z', sage) +
      path('M-4 62l20-4 13 3 19-10 19 4 24-12 32 9v22H-4Z', dark) +
      rect(46, 41, 48, 22, light) + rect(82, 42, 12, 22, sage) +
      path('M44 40c2-13 12-23 26-23 14 0 23 10 25 23Z', ochre) +
      line('M45 39q15-3 48 0m-45-5q20-5 44 0m-39-6q16-5 35-2m-27-7q-6 9-7 18m17-20q-3 9-1 20m6-19q5 9 7 19', dark, .7) +
      path('M70 17l4-.6q7 7 10 22h-5q-2-15-9-21Z', dark) + rect(42, 39, 55, 4, dark) +
      path('M53 63v-8a3 3 0 0 1 6 0v8Zm14-10v-4h4v4Zm8 0v-4h4v4Z', dark) +
      path('M-5 75l16-6 14 1 20-8 21 1 15-3 23 2 20-8v20Z', dark) +
      line('M29 72l13-5m2 2 12-3m17-1 7-2m13 5 18-5m-7 6 12-4', sage, .8) +
      line('M35 11v4m-2-2h4m67 3v5m-2.5-2.5h5', light, .8);
  }

  function passage() {
    const teal = '#387773', dark = '#214d53', mist = '#a5c1a2', red = '#c7633f';
    return rect(0, 0, 120, 74, mist) + circle(88, 18, 11, light) +
      rect(0, 36, 120, 39, teal) + line('M0 37h34m59 0h27m-115-11h18m-11-2h21m60 4h21', light, .8) +
      path('M-3 47l16-5 9 2 12-3 12 4 15-4 18 3 12-3 10 2 23-6v10L-3 54Z', dark) +
      path('M18 42l14 2 63-9-9 15-47 9Z', dark) +
      path('M20 44l14 2 59-9-2 3-56 9Z', light) +
      path('M35 42l1-9 41-6 9 9Z', light) +
      path('M44 32v-5l23-4 4 6Z', light) + path('M48 26l-2-10 9-1 3 10Z', red) + path('M46.2 18l-.5-2.5 9-1 .4 2.5Z', dark) +
      path('M46 15q-8-1-13-5-7-4-15-3 9-5 22 1 7 3 12 4Z', teal) +
      line('M30 42l-2-11m0 0 7 9m45-12-1-9m0 0-8 13', dark, .85) +
      series(9, i => circle(39 + i * 4.6, 36.8 - i * .66, 1, dark)) +
      path('M-5 60q14-11 25-4t24 1q12-7 24-2t25-3q14-9 30-5v28H-5Z', teal) +
      line('M-2 62q12-9 22-5t16 4m13-2q9-6 19-3t19 0m7-3 7-3q8-3 19-2M1 69q12-6 21-3m12 2q10 1 20-4m6-1 12 1m9-1q7-2 14-6m6-1q7-3 18-2', light, .95);
  }

  function terminal() {
    const plum = '#754b52', dark = '#4d3646', blush = '#c68c7c', yellow = '#e9b86d';
    return rect(0, 0, 120, 74, plum) + sunburst(61, 12, 17, 84, 44, blush) +
      circle(61, 12, 13, yellow) +
      path('M-2 51l11-9 7 1 1-8 8 2 1 7 10-2 5 4v28H-2Zm80-4 6-8 7 1 2-8 9 3 1 9 10-3 9 4v28H78Z', dark) +
      path('M10 67l6-21 17-3 5-9 20-16 22 11 8 9 17 2 5 25Z', blush) +
      path('M33 47l6-12 22-18 21 17 5 10-2 28H33Z', light) +
      path('M29 44l8-12 24-18 24 18 5 10-4 1-5-9-20-15-20 16-6 10Z', dark) +
      path('M43 69V52c0-21 34-26 34-3v18Z', dark) +
      line('M40 65V51c0-24 40-31 40-3v17', plum, 1.1) +
      path('M49 66v-8q10-16 21-1v9Z', yellow) +
      line('M16 50l17-4m-18 8 17-4m55-8 18 2m-17 2 17 2', dark, 1.1) +
      path('M19 61l2-7 4-.7-1 7Zm8-2 1-6 4-.5-1 6ZM88 53v6l5 1-1-7Zm8 2 1 6h4l-1-6Z', dark) +
      circle(61, 28.5, 4.5, dark) + circle(61, 28.5, 3.2, yellow) + line('M61 26.2v2.4l1.9 1.3', dark, .65) +
      path('M-2 66l42-6 12 3-6 11H-2Zm75-5 50-1v15H77Z', dark) +
      path('M28 75l29-15h1L37 75Zm56 0L64 60h2l28 15Z', yellow) +
      line('M44 72l32-.8m-25-2.5 21-.6m-15-2 12-.5', blush, .85);
  }

  const routes = [
    ['Alpine sunrise', '#a23925', '08', alpine],
    ['Coastal light', '#26565e', '12', lighthouse],
    ['Mountain viaduct', '#385346', '16', viaduct],
    ['Radio relay', '#304764', '20', relay],
    ['Orbital mail', '#36465b', '24', orbital],
    ['Night observatory', '#365b4e', '28', observatory],
    ['Ocean passage', '#285b60', '32', passage],
    ['Central terminal', '#714b51', '40', terminal],
  ];

  // Small irregular ink skips lend the illustrations the texture of relief printing.
  const inkSkips = series(340, i => {
    const hash = k => { const n = Math.sin(i * 211.21 + k * 71.34) * 43932.543; return n - Math.floor(n); };
    const x = (hash(1) * 120).toFixed(1), y = (hash(2) * 74).toFixed(1);
    return `M${x} ${y}l${(.14 + hash(3) * .75).toFixed(2)} -.12`;
  });

  let stampId = 0;

  function draw(index) {
    const clipId = `prism-stamp-picture-${++stampId}`;
    const [title, ink, value, scene] = routes[index] || routes[0];
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 140 112" role="img" aria-label="Prism Post, ${title}">
      <path d="${paperEdge}" fill="${stock}" stroke="#b5a98a" stroke-width=".78"/>
      <path d="M10.5 10.5h119v90h-119Z" fill="none" stroke="${ink}" stroke-width=".7"/>
      <defs><clipPath id="${clipId}"><rect width="120" height="74"/></clipPath></defs>
      <g transform="translate(12 12) scale(.966667)"><g clip-path="url(#${clipId})">
        ${scene()}<path d="${inkSkips}" fill="none" stroke="${stock}" stroke-opacity=".37" stroke-width=".44"/>
      </g></g>
      <g fill="${ink}" font-family="Arial, Helvetica, sans-serif">
        <text x="14" y="94.7" font-size="8.3" font-weight="800" letter-spacing="1.25">PRISM POST</text>
        <path d="M15 97.2h72m4.5 0 2.8-1.7m-.1 1.7 2.8-1.7m-.1 1.7 2.8-1.7" fill="none" stroke="${ink}" stroke-width=".55"/>
        <text x="126" y="97" text-anchor="end" font-family="Georgia, 'Times New Roman', serif" font-size="14" font-weight="bold">${value}<tspan font-size="7" dy="-4">c</tspan></text>
      </g></svg>`;
  }

  globalThis.PrismStamps = Object.freeze({draw});
})();
