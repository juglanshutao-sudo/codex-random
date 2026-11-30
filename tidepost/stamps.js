(() => {
  "use strict";

  // Each illustration is drawn on the same little engraved plate.
  const plate = {
    1: ["盐灯屿", "#8a5434", "#efdfba", "02"],
    2: ["蓝布湾", "#405e79", "#dfe5da", "03"],
    3: ["钟匠岛", "#785246", "#eadeca", "04"],
    4: ["苔顶灯塔", "#415e49", "#e4e4c9", "05"],
    5: ["鲸骨港", "#73525e", "#ebdece", "08"],
    6: ["白帆岬", "#40686a", "#dce4d7", "10"]
  };
  function line(d, weight = 0.8) {
    return '<path d="' + d + '" fill="none" stroke-width="' + weight + '"/>';
  }
  function shape(d, fill, weight = 1.15) {
    return '<path d="' + d + '" fill="' + fill + '" stroke-width="' + weight + '"/>';
  }
  function circle(cx, cy, r, fill, weight = 0.85) {
    return '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="' + fill + '" stroke-width="' + weight + '"/>';
  }

  // The perforated silhouette is part of the plate and scales with the artwork.
  function perforations() {
    let outline = "M3 3";
    for (let i = 0; i < 13; i++) outline += " h1 q2 3.6 4 0 h1";
    for (let i = 0; i < 15; i++) outline += " v1 q-3.6 2 0 4 v1";
    for (let i = 0; i < 13; i++) outline += " h-1 q-2 -3.6 -4 0 h-1";
    for (let i = 0; i < 15; i++) outline += " v-1 q3.6 -2 0 -4 v-1";
    return outline + " Z";
  }
  const edge = perforations();

  const sea = line("M9 50q8-2 15 0t16 0t16 0t18 0 M9 54q8 1 15 0m5 0q10-2 20 0m7 0h20 M11 58q11-2 21 0m6 0h12m5 0q10-1 19 0 M12 62h8m4 0q9-2 18 0m5 0h12m5 0h10 M12 65h15m5-1h8m5 1h20", 0.65);
  const lightClouds = line("M11 27h12m-9-3h8m-4-2h7m28 12h9m-5-2h11m-3-2h7", 0.52);
  const gulls = line("M18 27q2-1 4 1 2-3 5-3m30-5q2-1 3 1 2-3 4-2", 0.85);

  function artwork(port, paper, hatch) {
    switch (port) {
      case 1: // A caged oil lamp on a stone quay.
        return lightClouds + sea +
          shape("M9 61q12-7 24-7l19 2 19 8 4 4H9z", hatch) +
          shape("M30 55q0-3 4-4l2-4h15l2 4q5 1 5 4v2H30z", hatch) +
          shape("M35 46q-5-9 0-18l3-2h10l3 2q5 10 0 18l-3 3H38z", paper) +
          line("M35 30q1 10 5 16m11-16q-1 10-5 16m-10-15L49 44m1-13L37 44", 0.8) +
          shape("M40 43q-2-3 1-6l2-5q4 6 3 9t-6 2z", "currentColor", 0.55) +
          shape("M31 28l5-5h14l5 5zM36 23l3-5h8l3 5z", hatch) +
          line("M39 18v-2a4 4 0 0 1 8 0v2M32 56h24m-22-3h19M23 33l5 1m-4 6 4-2m30-8 5-2m-5 8h7", 1);
      case 2: // A clothesline of dyed cloth above the bay.
        return lightClouds + sea + gulls +
          shape("M10 48l9-4 10 1 7 4 10-3 10 1 8-5 12 4v6H9z", hatch, 0.75) +
          line("M17 61l3-39m42 33 2-35", 2) +
          line("M14 23q29 9 54-3", 1.1) +
          shape("M24 26q4 1 9 1l-2 18q-5 4-10 1z", hatch) +
          shape("M36 27l12-1q-2 7-1 13-6 4-13 2z", paper) +
          shape("M52 25l8-2-2 11q0 4 2 5l-9 3q-2-4 1-17z", hatch) +
          line("M23 43q4 2 8-1m5-4q6 2 11-2m-7-7-2 6m6-7-2 6m10 4 6-2M11 64l12-6 10 3 7 6H11", 0.9);
      case 3: // A harbour clock tower. The clock's numerals are engraved ticks.
        return lightClouds + gulls + sea +
          shape("M9 59l10-7 5 1 7-5 7 4 12-4 13 4 12-2v17H9z", hatch, 0.85) +
          shape("M30 59V33h23v26l4 4H26z", hatch) +
          shape("M27 34l15-13 15 13z", hatch) +
          line("M42 21v-6m-3 5h6M29 35h26M33 58V39m17 0v19", 1) +
          circle(42, 40, 8.5, paper) + circle(42, 40, 6.8, paper, 0.5) +
          line("M42 34v1m0 10v1m-6-6h1m10 0h1m-6-4v4l4 2", 1.1) +
          shape("M38 60v-6a4 4 0 0 1 8 0v6z", "currentColor", 0.7) +
          line("M27 63h29m-44-4h6m39 0h8", 0.9);
      case 4: // A stone lighthouse on a crag, with a Fresnel lantern.
        return lightClouds + gulls + sea +
          shape("M9 59l8-2 8 2 7-6 10 1 5-4 8 4 5 1 3 4 10 1 6 6H7z", hatch) +
          shape("M35 55l4-24h9l4 24q-8 3-17 0z", paper) +
          shape("M38 37l10-4 1 5-12 5zm-2 13 14-5 1 5-15 5z", hatch, 0.55) +
          shape("M37 31h13v2H37zM38 23l5.5-4 5.5 4z", "currentColor", 0.75) +
          shape("M39 24h9v6h-9z", paper, 1) +
          line("M42 24v6m3-6v6m-8 1v-3m13 3v-3m-7-9v-3m-8 12-13-2m13 3-17 3m34-6 12-3m-12 5 17 2", 0.75) +
          line("M43 53v-4m-11 9 4-2m14 0 5 2m-35 5 6-2", 1.2);
      case 5: // A sounding whale, with scalloped flukes and ventral pleats.
        return lightClouds + sea + gulls +
          shape("M17 32q6-1 10 5-1-6 5-10 1 7-4 14 6 6 13 7c8-1 13-10 22-10q7 0 9 5-3 8-15 13-11 6-23 1-8-5-10-14-6-3-7-11z", hatch, 1.2) +
          shape("M28 41q8 13 17 10 8-2 14-7 6-5 13-1-6 11-19 14-15 4-25-16z", paper, 0.75) +
          line("M43 54q13 1 25-10m-24 12q11 1 23-8m-19 9q9 0 16-5m-8-5 3-1", 0.7) +
          shape("M46 50q-2 7-10 10 2-3 4-11z", hatch, 0.8) +
          circle(64, 42.2, 0.8, "currentColor", 0.5) +
          line("M58 36q1-6-2-8m3 8q2-5 5-6m-6 2q-1-4-4-4M11 60l4-3 4 3 3-1m41 1 4-2 5 2", 0.85);
      case 6: // A two-masted cutter, the wind pressing a curve into the sails.
        return lightClouds + gulls + sea +
          line("M44 56V18m-10 37V28M22 54l22-35 19 35", 0.9) +
          shape("M43 21q-2 15-17 28l16-2z", paper) +
          shape("M46 22q8 11 15 23-8 5-16 4z", hatch) +
          shape("M31 33q-3 13-12 19l12-2z", hatch, 0.85) +
          line("M40 30q-4 10-9 15m9-9-5 9m12-19 9 15m-9-10 6 12M17 54l31 1 17-5", 0.75) +
          shape("M19 53q18 4 45-2l-8 8q-19 4-32-1z", "currentColor") +
          line("M45 18l8 1-8 3m-13 5 6 1-6 2", 0.85) +
          line("M14 61l6-1m4 2q12 2 22 0m7 0 9-2", 0.8);
    }
  }

  let sequence = 0;
  function render(container, portId) {
    const port = Number(portId);
    if (!Number.isInteger(port) || !plate[port]) {
      container.replaceChildren();
      return;
    }
    const [name, ink, paper, value] = plate[port];
    const id = "tide-stamp-" + (++sequence);
    const hatch = "url(#" + id + "-hatch)";
    const bead = Array.from({ length: 16 }, (_, i) => circle(13 + i * 3.85, 11.6, 0.52, "currentColor", 0.3)).join("");
    const lowerPanel = shape("M11 69h62v14H11z", paper, 0.85) +
      line("M52 69v14m2-14v14M14 72h8m19 0h8m-35 8h8m19 0h8", 0.55);
    container.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" width="68" height="77" viewBox="0 0 84 96" role="img" aria-label="' + name + '邮票" style="color:' + ink + ';max-width:100%;height:auto;display:block">' +
      '<defs><pattern id="' + id + '-hatch" patternUnits="userSpaceOnUse" width="2.4" height="2.4"><rect width="2.4" height="2.4" fill="' + paper + '"/><path d="M-1 1l2-2M0 2.4l2.4-2.4m-.8 3.2 1.6-1.6" stroke="currentColor" stroke-width=".61"/></pattern><clipPath id="' + id + '-scene"><rect x="11.5" y="14" width="61" height="53"/></clipPath></defs>' +
      '<g stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">' +
      shape(edge, paper, 0.62) +
      '<rect x="8.3" y="8.8" width="67.4" height="78.4" rx=".5" fill="none" stroke-width="1.05"/>' +
      bead + '<rect x="11" y="14" width="62" height="53.6" fill="none" stroke-width="1.15"/>' +
      '<g clip-path="url(#' + id + '-scene)">' + artwork(port, paper, hatch) + '</g>' +
      lowerPanel + '</g><g fill="currentColor" font-family="Georgia,Times New Roman,serif" text-anchor="middle">' +
      '<text x="31.4" y="78.8" font-size="6.6" font-weight="bold" letter-spacing=".7">PORT POST</text>' +
      '<text x="63.2" y="80.8" font-size="12.6" font-weight="bold">' + value + '</text></g></svg>';
  }
  globalThis.TideStamps = { render };
})();
