/* Original chart symbols and coastline engravings, drawn in a 64-unit grid. */
const Art = (() => {
  const symbols = {
    boat: '<path d="M-26 2 Q-22 15 -9 17 L12 15 27 2 23 -2 -22 -2Z" fill="#ae482f" stroke="#263e37" stroke-width="2"/><path d="M-20 -3 -13 -9 15 -9 23 0 -19 1Z" fill="#efe0b5" stroke="#263e37" stroke-width="2"/><path d="M-8 -9 -5 -19 7 -19 13 -9Z" fill="#f6edce" stroke="#263e37" stroke-width="2"/><path d="M-2 -16 4 -16 6 -11 -3 -11Z" fill="#486965"/><path d="M-10 -10 -10 -22 -13 -22" fill="none" stroke="#263e37" stroke-width="2"/><path d="M-19 6 Q-5 10 19 5" stroke="#f2cd8a" fill="none" stroke-width="2"/><path d="M-23 19 Q-15 22 -5 19 M2 20 Q11 21 19 17" fill="none" stroke="#547f73" stroke-width="1.6"/>',
    letter:
      '<path d="M-2 8V18 M-8 18Q-4 21 0 18 Q4 21 8 18" fill="none" stroke="#425d47" stroke-width="2"/><rect x="-16" y="-13" width="32" height="22" rx="2" fill="#f7cb66" stroke="#394d3b" stroke-width="2.5"/><path d="m-15 -11 15 12 15 -12 M-14 6l9 -8 M14 6l-9 -8" stroke="#705835" stroke-width="1.6" fill="none"/>',
    ring: '<circle r="13" fill="#c1d1b6" stroke="#374e44" stroke-width="2.4"/><circle r="6" fill="#759e92" stroke="#374e44" stroke-width="2"/><path d="M-9 12q2 11 15 7" fill="none" stroke="#374e44" stroke-width="2"/>',
    dock: '<path d="M-16 15V-14 M16 15V-14" stroke="#3f493a" stroke-width="5" stroke-linecap="round"/><path d="M-17 -10h35v15h-35Z" fill="#cfb78e" stroke="#404c3e" stroke-width="2.3"/><path d="M-11 -9V4 M-5 -9V4 M1 -9V4 M7 -9V4 M13 -9V4" fill="none" stroke="#746646" stroke-width="1.2"/><path d="M12 -14v-15l14 4-14 5" stroke="#45533f" fill="#ba5233" stroke-width="2"/>',
    arrow:
      '<path d="m-13 -9 9 9-9 9 m12 -18 9 9-9 9" fill="none" stroke="currentColor" stroke-width="4.4" stroke-linejoin="round" stroke-linecap="round"/>',
    check:
      '<circle r="12" fill="#e1e6c1" stroke="#506b52" stroke-width="2"/><path d="m-6 0 4 5 9-11" fill="none" stroke="#476846" stroke-width="2.5"/>',
  };
  function icon(name) {
    return (
      '<svg viewBox="-32 -32 64 64" aria-hidden="true">' +
      symbols[name] +
      "</svg>"
    );
  }
  function landOutline(c) {
    const edges = new Map(),
      pt = (x, y) => x + "," + y;
    function add(x, y, a, b) {
      let key = pt(x, y);
      if (!edges.has(key)) edges.set(key, []);
      edges.get(key).push([a, b]);
    }
    const land = (x, y) =>
      x >= 0 &&
      x < c.width &&
      y >= 0 &&
      y < c.height &&
      c.cells[y * c.width + x] === "#";
    for (let y = 0; y < c.height; y++)
      for (let x = 0; x < c.width; x++)
        if (land(x, y)) {
          if (!land(x, y - 1)) add(x, y, x + 1, y);
          if (!land(x + 1, y)) add(x + 1, y, x + 1, y + 1);
          if (!land(x, y + 1)) add(x + 1, y + 1, x, y + 1);
          if (!land(x - 1, y)) add(x, y + 1, x, y);
        }
    let d = "";
    while (edges.size) {
      const start = [...edges.keys()][0].split(",").map(Number);
      let here = start,
        loop = [];
      do {
        loop.push(here);
        const k = pt(...here),
          es = edges.get(k);
        // At diagonal contact, turn right to keep the solid cell on the right.
        let n = 0;
        if (es.length > 1 && loop.length > 1) {
          const prev = loop[loop.length - 2],
            dx = here[0] - prev[0],
            dy = here[1] - prev[1];
          const right = es.findIndex(
            ([x, y]) => x - here[0] === -dy && y - here[1] === dx,
          );
          if (right >= 0) n = right;
        }
        here = es.splice(n, 1)[0];
        if (!es.length) edges.delete(k);
      } while (pt(...here) !== pt(...start));
      loop = loop.map(([x, y]) => [x * 64, y * 64]);
      const len = loop.length;
      const toward = (a, b, f) =>
        [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f].join(" ");
      loop.forEach((v, i) => {
        const p = loop[(i + len - 1) % len],
          n = loop[(i + 1) % len];
        d +=
          (i ? " L" : "M") +
          toward(v, p, 0.33) +
          " Q" +
          v.join(" ") +
          " " +
          toward(v, n, 0.33);
      });
      d += " Z ";
    }
    return d;
  }
  function chart(c, s, last, bearing = null, instance = "chart") {
    const w = c.width * 64,
      h = c.height * 64,
      d = landOutline(c),
      at = (i) => [(i % c.width) * 64 + 32, Math.floor(i / c.width) * 64 + 32],
      labels = [];
    let layers =
      '<defs><pattern id="sea" width="63" height="51" patternUnits="userSpaceOnUse"><path d="M3 19q4 -2 8 0t9 -1 M32 36q5 -2 10 0" fill="none" stroke="#78a89b" stroke-width=".9" opacity=".55"/></pattern><pattern id="sand" width="17" height="21" patternUnits="userSpaceOnUse"><path d="m2 5 3 -1 m7 9 2 -1" stroke="#a79b71" stroke-width="1" opacity=".65"/></pattern><clipPath id="mapClip"><rect width="' +
      w +
      '" height="' +
      h +
      '"/></clipPath></defs>';
    layers +=
      '<rect width="' +
      w +
      '" height="' +
      h +
      '" fill="' +
      (s.tide ? "#b3caca" : "#bad8c9") +
      '"/><g clip-path="url(#mapClip)"><rect width="' +
      w +
      '" height="' +
      h +
      '" fill="url(#sea)"/>';
    for (const [width, color] of [
      [22, "#96bcad"],
      [20, s.tide ? "#b3caca" : "#bad8c9"],
      [12, "#90b7a8"],
      [10, "#b3cec0"],
      [4, "#657c5d"],
    ])
      layers +=
        '<path d="' +
        d +
        '" fill="none" stroke="' +
        color +
        '" stroke-width="' +
        width +
        '" stroke-linejoin="round"/>';
    layers +=
      '<path d="' +
      d +
      '" fill="#ded4ae"/><path d="' +
      d +
      '" fill="url(#sand)"/>';
    for (let i = 0; i < c.cells.length; i++) {
      let [x, y] = at(i);
      const k = c.cells[i];
      if (k === "#") {
        const offset = ((i * 17) % 15) - 7;
        layers +=
          '<g transform="translate(' +
          (x + offset) +
          " " +
          (y + offset) +
          ')" stroke="#8d8d65" stroke-width="1.3" fill="none"><path d="' +
          (i % 3
            ? "m-8 3 4 -5 5 1 3 -4 6 8 m-9 -4 3 4"
            : "m-7 4 1 -5 3 5 1 -10 2 9 4 -6 -1 7") +
          '"/></g>';
        continue;
      }
      const dir = Tides.flow(k, s.tide),
        rotation = { E: 0, S: 90, W: 180, N: 270 }[dir];
      let symbol =
        k === "*"
          ? s.mail & (1 << c.letters.indexOf(i))
            ? "check"
            : "letter"
          : k === "D"
            ? "dock"
            : "SM".includes(k)
              ? "ring"
              : null;
      if (dir)
        layers +=
          '<g transform="translate(' +
          x +
          " " +
          y +
          ") rotate(" +
          rotation +
          ')" color="#356e68">' +
          symbols.arrow +
          "</g>";
      if (symbol && i !== s.p)
        layers +=
          '<g transform="translate(' +
          x +
          " " +
          y +
          ')">' +
          symbols[symbol] +
          "</g>";
    }
    for (let x = 1; x < c.width; x++)
      layers +=
        '<path d="M' +
        x * 64 +
        " 0v" +
        h +
        '" stroke="#486854" opacity=".27" stroke-width=".9" stroke-dasharray="2 3"/>';
    for (let y = 1; y < c.height; y++)
      layers +=
        '<path d="M0 ' +
        y * 64 +
        "h" +
        w +
        '" stroke="#486854" opacity=".27" stroke-width=".9" stroke-dasharray="2 3"/>';
    if (last && last.from !== s.p) {
      const points = [last.from, last.entry, s.p]
        .map((i) => at(i).join(","))
        .join(" ");
      layers +=
        '<polyline points="' +
        points +
        '" fill="none" stroke="#855533" stroke-width="2.5" opacity=".68" stroke-dasharray="4 4"/>';
    }
    if (bearing) {
      const [ox, oy] = at(s.p),
        [ex, ey] = at(bearing.entry),
        [lx, ly] = at(bearing.p);
      // Offset strokes keep out-and-back drift visible when the landing is the start.
      if (s.p !== bearing.entry)
        layers +=
          '<path d="M' +
          ox +
          " " +
          (oy - 4) +
          " L" +
          ex +
          " " +
          (ey - 4) +
          '" stroke="#8a3d25" stroke-width="3" fill="none"/>';
      if (bearing.pushed)
        layers +=
          '<path d="M' +
          ex +
          " " +
          (ey + 4) +
          " L" +
          lx +
          " " +
          (ly + 4) +
          '" stroke="#743821" stroke-width="3.5" stroke-dasharray="4 3" fill="none"/>';
      layers +=
        '<circle cx="' +
        lx +
        '" cy="' +
        ly +
        '" r="25" fill="none" stroke="#8a3d25" stroke-width="2.2" stroke-dasharray="3 2"/>';
    }
    const [x, y] = at(s.p);
    layers +=
      '<g transform="translate(' +
      x +
      " " +
      y +
      ')">' +
      symbols.boat +
      "</g></g>";
    for (let i = 0; i < c.width; i++)
      labels.push(
        '<text x="' +
          (32 + 64 * i) +
          '" y="-8">' +
          String.fromCharCode(65 + i) +
          "</text>",
      );
    for (let i = 0; i < c.height; i++)
      labels.push(
        '<text x="-13" y="' + (36 + 64 * i) + '">' + (i + 1) + "</text>",
      );
    const svg =
      '<svg id="chartSvg" role="img" aria-label="Harbor chart" viewBox="-24 -22 ' +
      (w + 30) +
      " " +
      (h + 28) +
      '"><g fill="#5f6656" text-anchor="middle" font-size="9" font-family="monospace">' +
      labels.join("") +
      "</g>" +
      layers +
      '<rect width="' +
      w +
      '" height="' +
      h +
      '" fill="none" stroke="#617864" stroke-width="1.4"/></svg>';
    return svg
      .replaceAll("chartSvg", instance + "Svg")
      .replace(
        /id="(sea|mapClip|sand)"/g,
        (_, id) => 'id="' + instance + id + '"',
      )
      .replace(
        /url\(#(sea|mapClip|sand)\)/g,
        (_, id) => "url(#" + instance + id + ")",
      );
  }
  return { chart, icon };
})();
