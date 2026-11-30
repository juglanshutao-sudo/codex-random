/* Articulated, pierced-leather shadow figures. Geometry is in stage units, with
   the origin between each figure's feet. All colors and strokes travel in the SVG. */
(() => {
  "use strict";

  const ink = "#37271e";
  const red = "#973f35";
  const scarlet = "#b65843";
  const oxblood = "#69352c";
  const honey = "#d5a04f";
  const ochre = "#ba7d37";
  const skin = "#e5b875";
  const jade = "#567960";
  const deepJade = "#364f43";
  const lightJade = "#89956b";
  const umber = "#51372b";

  // A light passing through unevenly dyed leather brightens the thin center of a piece.
  const pigments = {
    [red]: ["#612f29", "#ad5140", "#934332", "#562f28"],
    [scarlet]: ["#863c32", "#c67454", "#af563e", "#754032"],
    [oxblood]: ["#4f3027", "#814437", "#69362e", "#493027"],
    [honey]: ["#b37938", "#e3b66b", "#d6a055", "#9e6e36"],
    [ochre]: ["#975f30", "#ce984c", "#b77c39", "#8d5d31"],
    [skin]: ["#c18a51", "#edd198", "#dfb17a", "#b47a4b"],
    [jade]: ["#3d5846", "#729073", "#567760", "#344d40"],
    [deepJade]: ["#2f443a", "#526b50", "#3c5947", "#293c34"],
    [lightJade]: ["#637b57", "#a3ad78", "#849468", "#526d51"],
    [umber]: ["#3c2b21", "#624231", "#4e3529", "#362821"]
  };
  let copies = 0;
  const fieldTemplate = Object.entries(pigments).map(([hex, tones]) =>
    `<linearGradient id="PIGMENT-${hex.slice(1)}" x1="0" y1="0" x2="1" y2=".64">${tones.map((tone,i) =>
      `<stop offset="${[0,.36,.72,1][i]}" stop-color="${tone}"/>`).join("")}</linearGradient>`).join("");
  function dyed(art) {
    const prefix = `shadow-hide-${++copies}-`;
    const defs = fieldTemplate.replaceAll("PIGMENT-", prefix);
    const pieces = art.replace(/fill="(#[0-9a-f]{6})"/g, (attr, color) =>
      Object.hasOwn(pigments,color) ? `fill="url(#${prefix}${color.slice(1)})"` : attr);
    return `<defs>${defs}</defs><g opacity=".965">${pieces}</g>`;
  }

  const part = (d, fill, w = 2, edge = ink) =>
    `<path d="${d}" fill="${fill}" fill-rule="evenodd" stroke="${edge}" stroke-width="${w}"/>`;
  const stroke = (d, width = 1.3, color = ink) =>
    `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}"/>`;
  const disc = (x, y, r, color, edge = ink, width = 1) =>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}" stroke="${edge}" stroke-width="${width}"/>`;
  const put = (x, y, art, angle = 0, scale = 1) =>
    `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${scale})">${art}</g>`;
  const rotate = (art, angle, x, y, joint) =>
    `<g${joint ? ` data-joint="${joint}"` : ""} transform="rotate(${angle} ${x} ${y})">${art}</g>`;
  const rounded = n => Number(n.toFixed(2));
  const n = (value, fallback = 0) => Number.isFinite(Number(value)) ? Number(value) : fallback;

  // Closed cuts use the even-odd rule so light actually passes through the hide.
  function almond(x, y, rx, ry, degrees = 0) {
    const a = degrees * Math.PI / 180;
    const p = (u, v) => `${rounded(x + u * Math.cos(a) - v * Math.sin(a))} ${rounded(y + u * Math.sin(a) + v * Math.cos(a))}`;
    return `M${p(-rx, 0)}Q${p(0, -2 * ry)} ${p(rx, 0)}Q${p(0, 2 * ry)} ${p(-rx, 0)}Z`;
  }
  function flowerCuts(x, y, radius, size = 1) {
    return Array.from({ length: 6 }, (_, i) => {
      const a = i * Math.PI / 3;
      return almond(x + radius * Math.cos(a), y + radius * Math.sin(a), 2.6 * size, 1.2 * size, i * 60);
    }).join(" ");
  }
  function pin(x, y, radius = 3.4) {
    return disc(x, y, radius, honey, ink, 1.25) + disc(x, y, Math.max(.65, radius * .32), ink, "none");
  }
  function rosette(x, y, scale = 1, petals = honey, center = red) {
    const bloom = Array.from({ length: 8 }, (_, i) =>
      rotate(part("M0 -2 Q-4 -5 -1 -9 Q3 -9 3 -6 Q3 -3 0 -2Z", petals, 1), i * 45, 0, 0)).join("");
    return put(x, y, bloom + disc(0, 0, 3.2, center), 0, scale);
  }
  const cloud = stroke("M-10 3 Q-6 6 -2 2 Q0 -1 -2 -2 Q-5 -3 -5 0 Q-5 2 -3 1 M-1 2 Q0 -6 5 -6 Q9 -6 8 -2 Q7 1 4 -1 M2 3 Q7 0 11 3 Q14 5 17 1", 1.35);
  function feather(x, y, angle, scale, color) {
    const barbs = Array.from({length: 8}, (_, i) => {
      const k = i * 6;
      const lift = 1 - i / 13;
      return stroke(`M${-8-k} ${rounded(-2-k*.52)}q-4 ${rounded(-4*lift)} -5 ${rounded(-8*lift)} m4 6 q-6 0 -9 -3`, 1.15);
    }).join("");
    return put(x, y,
      part("M1 3 Q-26 -7 -46 -24 Q-56 -32 -70 -34 Q-56 -35 -50 -29 Q-46 -30 -39 -24 L-42 -28 Q-32 -22 -28 -16 L-30 -21 Q-20 -18 -16 -10 L-17 -14 Q-5 -8 1 0Z", color, 1.15) +
      barbs + stroke("M2 4Q-32 -15 -49 -28Q-64 -40 -77 -33", 1.25), angle, scale);
  }
  function rotatedPoint(point, pivot, degrees) {
    const angle = degrees * Math.PI / 180;
    const dx = point[0] - pivot[0], dy = point[1] - pivot[1];
    return [pivot[0] + dx * Math.cos(angle) - dy * Math.sin(angle),
      pivot[1] + dx * Math.sin(angle) + dy * Math.cos(angle)];
  }
  function rodPaths(geometry, pose) {
    const { waist, shoulder, elbow, wrist, neck, anchors } = geometry;
    const hand = rotatedPoint(rotatedPoint(rotatedPoint(wrist, elbow, pose.elbow), shoulder, pose.arm), waist, pose.body);
    const collar = rotatedPoint(neck, waist, pose.body);
    const pathFor = (p, bottom) => `M${rounded(p[0])} ${rounded(p[1])}L${bottom} 230`;
    return [pathFor(collar, anchors[0]), pathFor(hand, anchors[1])];
  }
  function rods(geometry, pose) {
    const [support, hand] = rodPaths(geometry, pose);
    return `<g opacity=".69" data-puppet-rods="">${stroke(support,1.45,"#4d3e30")}${stroke(hand,1.25,"#4d3e30")}</g>`;
  }

  // Sun Wukong — swept pheasant plumes, a simian mask, cloud collar,
  // lamellar cuirass, tiger-skin kilt and a gold-banded iron staff.
  const monkeyRig = {
    waist: [-4,-105], shoulder: [1,-175], elbow: [33,-148],
    wrist: [62,-166], neck: [-8,-205], anchors: [-100, 5]
  };
  function monkeyLegs() {
    return (
      // Far thigh and upturned embroidered shoe.
      part("M-14 -111Q-25 -97 -34 -85L-54 -65Q-62 -60 -63 -53Q-64 -46 -58 -43Q-49 -43 -43 -50L-17 -69Q-4 -81 4 -98Z", oxblood) +
      part("M-60 -58Q-67 -53 -69 -40L-75 -17L-69 -12L-59 -18L-52 -40Q-47 -50 -52 -56Z", red) +
      part("M-66 -48L-54 -44L-58 -34L-69 -37ZM-70 -33L-59 -30L-62 -23L-72 -25Z", ochre, 1.4) +
      stroke("M-66 -46l10 6m-13 1l12 7m-14 2l10 6",1.1) +
      part("M-73 -23Q-69 -18 -61 -19Q-62 -13 -58 -10Q-54 -7 -49 -9Q-48 -5 -54 -3Q-63 -1 -72 -6L-83 -9Q-87 -11 -84 -16Q-79 -21 -80 -25Q-76 -28 -73 -23Z", umber, 2) +
      stroke("M-84 -13Q-73 -12 -65 -7Q-59 -4 -52 -6", 1.7, honey) +
      pin(-56,-52,3.3) +
      stroke("M-50 -59q13 -10 19 -17m-22 16q8 -6 14 -13m-6 1q9 -6 16 -16",.9,ochre) +
      put(-35,-75,cloud,-38,.45) +
      // Near leg reaches forwards in a low opera stance.
      part("M-8 -108Q10 -103 21 -91L49 -66Q55 -60 54 -53Q53 -45 45 -43Q38 -43 34 -49L16 -63L-9 -75Q-21 -84 -18 -96Z", red) +
      part("M-9 -93Q15 -82 35 -60L43 -62Q23 -87 0 -99Z", scarlet, 1.25) +
      stroke("M-2 -82Q11 -78 24 -64M11 -86Q28 -76 37 -63", 1.7) +
      put(15,-77,cloud,35,.59) +
      stroke("M25 -70q6 3 10 9m-8 -11q6 3 10 9m-7 -10q5 2 9 8",.8,honey) +
      part("M39 -59Q46 -65 52 -58Q57 -53 52 -42L42 -22L45 -14L36 -11L29 -17L28 -22L35 -47Z", red) +
      part("M39 -48L52 -43L49 -36L36 -41ZM35 -37L47 -32L44 -25L32 -30ZM32 -27L43 -22L42 -17L30 -19Z", honey, 1.3) +
      stroke("M40 -45l10 8m-14 -3l9 9m-13 -1l9 8",1.05) +
      part("M29 -21Q35 -17 43 -19L46 -13Q52 -11 57 -15Q61 -17 62 -13Q61 -7 54 -4Q44 0 35 -2L25 -2Q21 -4 24 -10Z", umber) +
      stroke("M24 -7Q36 -8 42 -6Q53 -6 60 -13",1.8,honey) +
      put(47,-12,cloud,0,.43) + pin(46,-54,3.7)
    );
  }
  function monkeyBackArm() {
    return (
      part("M-20 -186Q-31 -186 -42 -175L-58 -164Q-62 -157 -57 -152Q-52 -149 -45 -154L-21 -166L-12 -174Z", red) +
      part("M-32 -181L-44 -173L-40 -163L-29 -170Z", honey, 1.4) +
      part("M-60 -164Q-66 -175 -72 -194L-65 -198Q-57 -183 -50 -168Q-48 -161 -53 -157Q-58 -155 -60 -164Z", skin) +
      part("M-70 -193L-64 -198L-58 -184L-65 -180Z", ochre, 1.3) +
      stroke("M-69 -188l7 -4m-5 8l7 -4",1) +
      part("M-71 -192Q-77 -195 -79 -200L-85 -206Q-87 -208 -85 -209Q-83 -210 -77 -205L-84 -216Q-85 -219 -83 -219L-74 -208L-80 -221Q-80 -223 -78 -223L-69 -209L-71 -217Q-71 -220 -69 -219L-64 -206L-60 -207Q-60 -204 -63 -200L-65 -194Z",skin,1.55) +
      stroke("M-76 -206Q-70 -205 -69 -199",.95) + pin(-55,-160)
    );
  }
  function monkeyHead() {
    const plumes =
      feather(-3,-252,-5,1.14,honey) + feather(-9,-252,21,1.14,red) +
      stroke("M-15 -248Q-61 -291 -95 -283Q-104 -280 -105 -273Q-87 -290 -68 -276",1.6) +
      stroke("M-11 -250Q-45 -309 -78 -307Q-89 -306 -90 -298Q-79 -309 -65 -300",1.55) +
      part("M-88 -282Q-96 -285 -103 -280Q-107 -276 -105 -274Q-103 -274 -102 -277Q-98 -280 -96 -277Q-92 -279 -88 -282Z",oxblood,1) +
      part("M-73 -304Q-81 -309 -88 -304Q-92 -300 -89 -298Q-88 -303 -83 -301Q-79 -303 -73 -304Z",ochre,1);
    return (
      plumes +
      part("M-15 -216Q-13 -204 -21 -198L-9 -188L10 -193L14 -205L4 -219Z",honey,1.8) +
      stroke("M-8 -211Q-7 -203 2 -198M-2 -212Q0 -208 6 -206",1.35) +
      // Dark bristling jaw and ear are seen through the lighter face pieces.
      part("M-21 -237Q-23 -227 -19 -221L-24 -218L-18 -215L-21 -212L-13 -212L-12 -207L-7 -210L-4 -204L0 -208L7 -202L11 -207L18 -204L20 -210L27 -213Q30 -217 25 -226L10 -244Z",umber) +
      part("M-15 -239Q-8 -250 5 -246Q17 -247 20 -238L21 -234Q22 -231 28 -230L34 -227Q37 -223 33 -221L27 -220Q29 -217 26 -215L30 -213Q28 -209 23 -208Q19 -207 19 -204Q12 -201 6 -207L3 -211Q-3 -216 -9 -218Q-14 -220 -18 -227Z",skin,1.8) +
      part("M-11 -237Q-5 -245 4 -243Q10 -241 14 -243L18 -239Q13 -239 12 -236Q8 -238 5 -234Q0 -229 3 -224Q7 -218 13 -217Q15 -222 21 -222L26 -220Q18 -220 17 -214Q10 -213 3 -217Q-3 -221 -8 -222Q-13 -224 -13 -229Z",scarlet,1.1) +
      part("M1 -234Q7 -237 16 -235Q11 -229 4 -230Q2 -231 1 -234Z","#eac88a",1.3) +
      disc(10,-233,1.9,ink,"none") + stroke("M0 -237Q7 -243 15 -239Q18 -239 20 -242",2.5) +
      stroke("M17 -236Q17 -231 22 -229L30 -227M30 -224q3 -1 3 1m-16 10q3 -3 8 -2m-12 4q2 4 7 4",1.2) +
      part("M-12 -235Q-21 -241 -23 -234Q-25 -227 -16 -224Q-11 -223 -9 -226Z",ochre,1.5) +
      stroke("M-18 -234Q-22 -235 -20 -230Q-19 -228 -15 -228Q-18 -230 -16 -232",1.25) +
      stroke("M-8 -233q-2 5 3 9m-2 -2q1 5 6 7m-7 -4q0 3 4 6m-2 0q2 3 5 4m0 -3q4 4 8 4m9 2q1 2 4 2m-13 -8q3 3 6 3",.79) +
      stroke("M-12 -218l3 3m-5 -2l3 3m2 -1l3 4m2 -2l3 4",.85,ochre) +
      disc(29,-225,1.15,ink,"none") +
      stroke("M22 -225q2 -2 4 -1m-6 7q2 -2 4 -2",.9) +
      // Jeweled opera coronet, with the gilt hoop running across the brow.
      part("M-23 -238Q-27 -243 -26 -250L-30 -255Q-26 -256 -21 -252L-24 -263Q-18 -263 -13 -254L-13 -267Q-9 -268 -5 -257L-1 -271Q4 -269 4 -259L10 -266Q15 -263 11 -253L18 -258Q22 -254 16 -247L19 -244L13 -239Q-1 -246 -15 -239Z", red,1.9) +
      part("M-23 -245Q-9 -254 15 -246L17 -242Q2 -246 -12 -241L-21 -237Z",honey,1.5) +
      stroke("M-20 -247q5 -3 7 -2q4 -3 7 -3q5 -2 9 0q4 1 9 2",1.5,honey) +
      rosette(-12,-251,.65,honey,red) + rosette(3,-253,.71,honey,jade) +
      disc(-2,-264,2.6,honey) + disc(-23,-252,2.3,honey) +
      part("M-20 -239Q-28 -239 -30 -230L-26 -233L-28 -226Q-21 -229 -18 -235Z",red,1.1)
    );
  }
  function monkeyTorso() {
    const scaleRows = [];
    for (let r = 0; r < 4; r++) {
      const count = r < 2 ? 5 : 4;
      for (let c = 0; c < count; c++) {
        const x = -19 + c * 6 + (r % 2) * 3, y = -166 + r * 6;
        scaleRows.push(put(x,y,part("M-3 -2Q0 -3 3 -2L2.6 1.5L0 4L-2.5 2Z", r%2 ? ochre : honey,.8) + stroke("M0 -1v3",.65),-8));
      }
    }
    return (
      // Fluttering ribbons emerge behind the armor.
      part("M-20 -120Q-41 -125 -54 -112Q-68 -100 -88 -105Q-74 -94 -59 -101Q-73 -88 -88 -91Q-62 -79 -43 -99Q-33 -109 -16 -108Z",red,1.7) +
      stroke("M-26 -117Q-45 -117 -55 -107Q-65 -97 -75 -99M-79 -90q14 6 26 -6",1.3,honey) +
      part("M-17 -119Q-34 -103 -48 -94Q-58 -86 -65 -88Q-62 -81 -53 -82Q-47 -82 -38 -89L-47 -78Q-40 -78 -30 -85L-6 -107Z",ochre,1.4) +
      // Skirt of cuirass plates, individually pierced.
      part("M-19 -127Q-32 -116 -48 -105L-45 -101L-49 -96L-43 -91L-44 -87L-37 -83L-35 -79Q-20 -82 -3 -98L4 -112Z " +
        almond(-36,-102,6,2,-35)+" "+almond(-30,-96,6,2,-38)+" "+almond(-21,-94,6,1.8,-45),honey,1.35) +
      part("M-13 -128Q2 -125 18 -119Q18 -107 24 -96L20 -95L22 -89L16 -89L15 -82L12 -85L7 -79L3 -82L-2 -76L-6 -83L-12 -78L-15 -84L-21 -81L-24 -87L-29 -84Q-27 -105 -13 -128Z "+
        flowerCuts(-6,-96,5.1,.89),ochre,1.6) +
      stroke("M-18 -118l-7 17l9 -9l-6 14M-10 -118l-6 14l9 -9l-3 8M4 -117l2 10l3 -8l4 13M13 -112q3 9 4 15M-22 -91l-2 6m32 -4l4 5",1.7) +
      part("M9 -126Q21 -125 24 -114Q27 -100 39 -92Q32 -88 27 -91L25 -88L21 -91L16 -89Q8 -99 3 -118Z "+
        almond(18,-107,5,1.8,58)+" "+almond(24,-99,4,1.5,47),honey,1.4) +
      stroke("M-42 -103q9 -5 17 -12m-17 20q7 -2 12 -7m-8 11q7 -3 11 -8m12 -15q10 -4 16 -2m-15 7q7 -5 11 -4m9 9q4 5 5 11m-7 -6l4 7m19 -3q6 6 10 7",.9) +
      put(-4,-110,cloud,-14,.5) +
      // Torso and curved cloud collar.
      part("M-15 -203Q-27 -198 -31 -183Q-31 -166 -24 -145L-19 -123Q-4 -113 15 -124L19 -147L15 -167L14 -190L4 -199Z",red) +
      part("M-18 -180Q-7 -184 8 -182L14 -165L14 -146Q2 -139 -18 -139L-25 -160Z",ochre,1.4) +
      scaleRows.join("") +
      part("M-25 -147Q-6 -141 15 -148L15 -139Q1 -133 -22 -137Z",oxblood,1.2) +
      part("M-23 -137Q-12 -133 14 -140L16 -128Q0 -123 -21 -125Z",honey,1.45) +
      put(-11,-131,cloud,0,.5) + disc(8,-132,2.5,red) +
      part("M-22 -127Q-9 -122 14 -129L16 -123Q0 -117 -20 -120Z",red,1.3) +
      part("M-21 -197Q-19 -201 -15 -202Q-8 -196 1 -198L8 -202Q13 -197 13 -191Q18 -192 24 -183Q16 -184 14 -178Q5 -175 -1 -180Q-5 -175 -10 -179L-15 -174Q-20 -184 -27 -179Q-25 -184 -29 -186Q-26 -192 -21 -192Z "+
        almond(-19,-190,3.7,1.5,-32)+" "+almond(-9,-186,4,1.6,36)+" "+almond(2,-185,4,1.6,-25),honey,1.4) +
      stroke("M-17 -199Q-5 -188 8 -199M-14 -199Q-3 -193 5 -198",1.45) +
      stroke("M-24 -185l4 -2m1 2l4 4m4 -2l4 3m8 -1l5 -2m2 2l5 1",.8) +
      disc(-4,-188,2.5,red)
    );
  }
  function monkeyArm(pose) {
    const staff =
      put(63,-166,part("M-2.5 -112Q0 -115 2.5 -112L2.5 133Q0 137 -2.5 133Z",oxblood,1.35) +
        part("M-2.8 -111Q0 -115 2.8 -111L2.8 -86L-2.8 -86ZM-2.8 109L2.8 109L2.8 133Q0 137 -2.8 133Z",honey,1.05) +
        stroke("M-2.7 -105h5.4m-5.4 4h5.4m-5.4 10h5.4m-5.4 3h5.4m-5.4 201h5.4m-5.4 3h5.4m-5.4 11h5.4m-5.4 3h5.4",.9),23);
    const lower =
      staff +
      part("M28 -151Q31 -158 40 -157L54 -166L60 -164L62 -157Q50 -149 39 -143Q30 -140 28 -151Z",skin,1.8) +
      part("M42 -158L54 -166L60 -157L47 -149Z",ochre,1.4) +
      stroke("M45 -157l5 6m-3 -8l5 6m-1 -8l5 6",1) +
      part("M55 -166Q54 -170 58 -172L64 -173Q67 -173 67 -170Q72 -170 72 -167Q72 -165 69 -164Q70 -160 67 -158Q63 -155 60 -157L56 -158L53 -161Z",skin,1.5) +
      stroke("M59 -167q2 -3 7 -3m-5 6l7 -3m-6 6l6 -2",.85) + pin(33,-148,3.2);
    const upper =
      part("M-4 -183Q4 -187 12 -180L20 -169L31 -158Q39 -156 39 -150Q39 -144 34 -142Q29 -139 24 -145L11 -153L-3 -164Q-9 -171 -4 -183Z",red,1.85) +
      part("M10 -173Q15 -173 21 -166L18 -159Q12 -157 7 -161L3 -164Z "+
        almond(13,-166,3.2,1.4,36),honey,1.25) +
      part("M19 -165L31 -155L25 -146L15 -154Z",oxblood,1.15) +
      stroke("M20 -162l8 7m-10 -4l8 7",1.15,honey) +
      part("M-8 -182Q-5 -190 4 -188Q10 -188 16 -182Q20 -177 17 -174L12 -175L11 -170L6 -172L3 -167L-1 -171L-6 -168Q-12 -174 -8 -182Z "+
        almond(0,-181,3.5,1.6,-39)+" "+almond(9,-180,3.5,1.6,36),ochre,1.35) +
      rotate(lower,pose.elbow,33,-148,"elbow") + pin(1,-175,3.9);
    return rotate(upper,pose.arm,1,-175,"arm");
  }
  const monkeyFixed = monkeyLegs();
  const monkeyUpper = monkeyBackArm() + monkeyHead() + monkeyTorso();

  // The Princess wears a phoenix crown and a long cloud-and-flower robe.
  // Her banana-leaf fan is carved right through along the lateral veins.
  const princessRig = {
    waist: [3,-110], shoulder: [-3,-182], elbow: [-36,-153],
    wrist: [-64,-172], neck: [4,-207], anchors: [105, -16]
  };
  function princessSkirt() {
    const trainCuts = [
      almond(29,-83,6.4,2.2,60),almond(34,-71,7,2.4,57),
      flowerCuts(47,-45,6,1.05),almond(53,-31,6,2.2,41),
      almond(62,-24,5.3,2,32),almond(71,-20,4,1.6,14)
    ].join(" ");
    const frontCuts = [
      flowerCuts(-15,-48,6,1.02),flowerCuts(-11,-74,4.9,.87),
      almond(-20,-30,5.8,2.25,-60),almond(-23,-21,4,1.8,-34)
    ].join(" ");
    const reeds = stroke("M-1 -96Q-2 -74 2 -60Q7 -42 8 -24M0 -89Q5 -77 4 -69M1 -72Q-5 -66 -2 -58M4 -60Q11 -63 9 -72M5 -51Q-2 -48 1 -40M8 -36Q14 -39 14 -46",1.15);
    return (
      // Two fine, slightly curled slippers show below the long hem.
      part("M-10 -20Q-17 -18 -22 -12Q-27 -9 -32 -13Q-35 -16 -36 -13Q-37 -7 -31 -5Q-22 -1 -10 -3L-4 -4L-3 -13Z",red,1.7) +
      stroke("M-34 -10Q-30 -3 -12 -6",1.25,honey) +
      part("M14 -17Q12 -11 6 -8Q1 -8 -1 -10Q-4 -12 -5 -9Q-5 -4 2 -2Q8 0 17 -2L24 -4L24 -13Z",oxblood,1.6) +
      stroke("M-3 -7Q2 -2 17 -5",1.15,honey) +
      // A trailing back panel. Its arabesque holes are clear against the screen.
      part("M4 -126Q21 -125 25 -107Q32 -87 46 -68Q60 -49 65 -36Q71 -22 88 -19Q76 -10 58 -16Q64 -11 70 -10Q49 -4 34 -14Q20 -20 10 -40L-6 -109Z "+trainCuts,red,1.6) +
      stroke("M18 -111Q30 -83 47 -62Q58 -48 66 -31Q72 -21 80 -20M28 -70Q33 -43 55 -24",1.8,honey) +
      stroke("M57 -18Q65 -15 77 -17M40 -62Q43 -56 45 -54",1.1) +
      part("M-9 -123Q9 -129 17 -114Q29 -87 38 -57Q48 -27 62 -15Q53 -12 46 -15Q37 -10 29 -14Q24 -9 15 -13Q6 -8 -2 -13Q-10 -9 -18 -14L-35 -15Q-23 -37 -22 -59Q-22 -83 -9 -123Z",oxblood,1.9) +
      // Wrapped garnet underskirt, gold hems and moving pleat lines.
      part("M-5 -118Q6 -119 11 -109Q15 -83 25 -53Q32 -30 44 -17Q33 -13 27 -18Q20 -13 11 -16Q2 -14 -7 -16L-26 -16Q-20 -41 -19 -68Z",scarlet,1.4) +
      stroke("M3 -109Q4 -66 21 -23M10 -97Q15 -55 29 -27M-3 -81Q-3 -53 4 -29M-9 -67Q-12 -45 -8 -27",1.4) +
      part("M-12 -121Q2 -119 7 -109Q7 -90 14 -69Q24 -43 29 -22L25 -17Q17 -18 13 -16Q2 -14 -6 -19L-18 -19L-24 -25Q-18 -48 -17 -71Q-17 -97 -12 -121Z",honey,1.55) +
      part("M-11 -117Q-3 -116 2 -109Q2 -90 9 -66Q19 -40 22 -23Q16 -19 9 -22Q3 -19 -5 -23L-16 -23L-19 -27Q-12 -53 -13 -77Z "+
        flowerCuts(0,-45,5.8,1)+" "+almond(-5,-64,4,1.65,-60)+" "+almond(2,-78,4.3,1.7,57),jade,1.1) +
      reeds +
      stroke("M-16 -30q3 -4 3 -8m-4 11q4 -4 5 -7m-3 9q4 -2 6 -6m23 6q2 -4 -1 -9m3 8q1 -4 -2 -10m5 8q0 -5 -4 -10",.83,honey) +
      put(2,-33,cloud,1,.67) + put(0,-98,cloud,75,.54) +
      // Long loose overgown on the left and curled outside edges.
      part("M-15 -121Q-24 -108 -24 -90Q-22 -69 -31 -49Q-37 -30 -48 -21Q-41 -21 -35 -24L-40 -17Q-32 -17 -24 -23L-25 -16Q-17 -17 -11 -25Q-5 -41 -5 -66Q-3 -94 -4 -118Z "+frontCuts,jade,1.6) +
      stroke("M-18 -109Q-21 -81 -24 -68Q-28 -43 -38 -29M-8 -104Q-9 -91 -9 -82",1.25,honey) +
      stroke("M-19 -89Q-15 -87 -14 -82M-18 -55Q-22 -53 -24 -47M-10 -48Q-6 -53 -8 -58",1.05) +
      // The diagonal green back panel and scalloped end distinguish the train.
      part("M9 -118Q24 -113 29 -95Q32 -75 42 -52Q50 -31 63 -21Q56 -19 50 -23Q52 -18 57 -16Q48 -13 41 -22Q42 -17 45 -14Q34 -12 27 -27Q17 -44 13 -68L3 -111Z "+
        flowerCuts(24,-78,4.8,.81)+" "+flowerCuts(35,-49,5.1,.86)+" "+almond(42,-32,6,1.7,56),deepJade,1.4) +
      stroke("M15 -106Q23 -93 24 -86M28 -70Q28 -61 33 -57M39 -43Q40 -35 46 -30",1.45,honey) +
      stroke("M18 -92q0 -7 -4 -11m6 8q0 -7 -4 -12m6 9q-1 -6 -5 -11m16 41q-2 -9 -6 -12m8 16q-2 -8 -6 -12m9 17q-2 -8 -7 -13m13 37q-2 -6 -6 -11m8 13q-1 -6 -5 -11",.85,ochre) +
      put(14,-103,cloud,63,.48) + put(45,-25,cloud,44,.47)
    );
  }
  function princessHairAndCrown() {
    // A built-up chignon and long silk ties form the back edge of the silhouette.
    const tresses =
      part("M8 -244Q28 -250 34 -230Q41 -206 30 -188Q26 -177 34 -167Q40 -160 41 -148Q36 -152 31 -154Q40 -145 38 -136Q29 -149 21 -150Q16 -153 14 -161Q13 -147 22 -138Q11 -141 6 -150Q2 -159 7 -173Q16 -190 10 -208L-1 -223Z",umber,1.7) +
      stroke("M23 -231Q32 -209 23 -186Q16 -172 26 -159M28 -223Q33 -207 26 -194M17 -197Q19 -183 14 -169Q10 -155 18 -149",1.2,ochre) +
      part("M23 -228Q41 -207 38 -184Q34 -162 45 -148Q54 -137 52 -125Q58 -134 54 -143Q49 -154 48 -167Q48 -176 52 -186Q58 -203 43 -225L32 -239Z",red,1.5) +
      stroke("M33 -229Q49 -209 46 -192Q38 -173 44 -158",1.35,honey);
    const phoenix =
      part("M6 -255Q11 -269 26 -273Q17 -269 16 -265Q27 -272 45 -272Q33 -267 23 -260Q39 -265 53 -261Q38 -259 26 -254L39 -255Q33 -249 21 -248L13 -246Z "+
        almond(23,-264,4.2,1.45,-31)+" "+almond(31,-257,5.4,1.3,-13),ochre,1.2) +
      part("M1 -256Q6 -265 4 -277Q2 -285 -6 -288L0 -289L-2 -293Q9 -291 13 -283Q18 -272 12 -258Z",jade,1.4) +
      stroke("M5 -286Q12 -275 8 -264",1.25,honey) +
      part("M10 -257Q14 -275 29 -287Q40 -297 47 -311Q50 -299 40 -287Q49 -293 55 -302Q52 -290 39 -282Q46 -283 51 -286Q47 -280 36 -277Q25 -270 21 -257Z "+
        almond(25,-277,5,1.5,-42)+" "+almond(35,-286,5,1.4,-48),deepJade,1.25) +
      stroke("M14 -257Q22 -273 36 -283Q44 -292 47 -302",1.06,honey) +
      feather(12,-260,124,.59,scarlet);
    return tresses + phoenix;
  }
  function princessHead() {
    const beads = (x,y,count) => Array.from({length:count},(_,i) =>
      disc(x+(i%2)*.25,y+i*3.9,1.6, i%2 ? honey : scarlet,ink,.6)).join("");
    return (
      princessHairAndCrown() +
      part("M-9 -218L9 -219Q10 -207 15 -201L12 -191Q0 -186 -12 -193L-10 -201Q-2 -207 -9 -218Z",skin,1.6) +
      stroke("M-5 -208Q-1 -206 4 -207M1 -204Q4 -202 8 -202",1.15) +
      // Narrow flat brow, ink eye, high bridge and a red lacquer lip.
      part("M-15 -244Q-7 -252 5 -249Q19 -246 22 -232Q23 -223 16 -218L4 -215Q-1 -209 -7 -207Q-11 -205 -17 -207Q-20 -208 -20 -212Q-25 -211 -26 -214L-23 -216L-27 -217L-25 -221Q-32 -221 -33 -224Q-33 -226 -29 -228L-24 -234Q-22 -241 -15 -244Z",skin,1.7) +
      part("M-24 -233Q-19 -235 -12 -234Q-16 -231 -19 -230Q-22 -229 -24 -233Z","#f1cd95",1.1) +
      disc(-20,-232,1.45,ink,"none") +
      stroke("M-24 -236Q-19 -242 -11 -237M-26 -232q-1 6 -5 7m3 2l3 1m2 13q3 1 6 -1",1.05) +
      part("M-25 -217Q-22 -218 -19 -216Q-20 -214 -24 -214L-27 -215Z",red,.7) +
      part("M-17 -244Q-10 -253 1 -254Q14 -257 23 -247Q34 -237 27 -222Q24 -217 15 -214L11 -210L8 -216Q15 -218 14 -224Q13 -231 7 -228Q3 -225 5 -220Q-2 -221 -2 -228Q-1 -234 -5 -238Q-8 -243 -17 -244Z",umber,1.6) +
      stroke("M-10 -245Q-1 -245 5 -235M-4 -246Q6 -245 10 -237M3 -247Q16 -244 18 -234",1.05,ochre) +
      part("M10 -227Q15 -230 16 -224Q17 -218 10 -217Q6 -217 6 -221",skin,1.15) +
      stroke("M10 -225q5 -2 3 3q-1 2 -3 2",.85) +
      disc(10,-216,2.6,honey,ink,.95) + stroke("M10 -214v8",.85) + disc(10,-205,2.5,red,ink,.8) +
      // Gilt crown, peonies, kingfisher ornaments and pendant pearls.
      part("M-24 -241Q-25 -246 -22 -250L-27 -254Q-23 -257 -17 -253L-21 -263Q-15 -264 -11 -256L-12 -270Q-8 -270 -5 -260Q-1 -267 2 -272Q7 -268 4 -260L14 -266L17 -263L14 -257L24 -260L26 -254L18 -248Q24 -248 25 -244L16 -240Q-1 -250 -20 -240Z "+
        almond(-12,-253,3.2,1.2,48)+" "+almond(1,-256,3,1.25,-60)+" "+almond(15,-251,3,1.2,-30),honey,1.4) +
      part("M-24 -244Q-6 -255 14 -248L18 -243Q-3 -249 -20 -239Z",jade,1.25) +
      rosette(-16,-250,.71,scarlet,honey) + rosette(-2,-254,.88,honey,red) + rosette(15,-251,.94,scarlet,honey) +
      rosette(27,-242,.73,honey,jade) +
      part("M21 -239Q30 -232 35 -235Q33 -229 24 -231L28 -226Q21 -225 17 -233Z",jade,1.2) +
      stroke("M-21 -247q-10 1 -10 8m20 -16q-5 -11 -14 -12",1.25) +
      disc(-31,-239,1.85,honey,ink,.65) + disc(-26,-267,2.1,red,ink,.8) +
      stroke("M21 -246Q24 -239 22 -232v14M26 -240q4 3 3 10v15M32 -239q5 4 4 10v8",.9) +
      beads(22,-229,4) + beads(29,-225,4) + beads(36,-225,3) +
      disc(22,-212,2.5,red,ink,.8) + disc(29,-209,2.3,jade,ink,.8) + disc(36,-212,1.8,red,ink,.7)
    );
  }
  function princessBackSleeve() {
    return (
      part("M15 -192Q33 -190 39 -172Q43 -157 49 -150Q57 -133 56 -117Q54 -103 65 -92Q72 -83 70 -72Q64 -86 55 -88Q64 -76 60 -62Q55 -76 47 -79Q41 -82 39 -88Q39 -78 44 -71Q34 -76 32 -85Q27 -101 35 -114Q43 -128 34 -140Q22 -153 11 -170Z "+
        almond(41,-157,4,1.4,61)+" "+almond(46,-144,5,1.8,60)+" "+flowerCuts(47,-105,4.5,.8),red,1.7) +
      stroke("M23 -178Q31 -174 34 -160Q38 -150 46 -140Q53 -128 47 -116Q40 -102 46 -92",1.55,honey) +
      stroke("M49 -100Q49 -88 61 -82M44 -92Q41 -86 46 -81",1.05) +
      part("M25 -168Q35 -162 41 -152Q47 -139 38 -131L28 -125L17 -129Q25 -140 21 -149L15 -157Z",jade,1.4) +
      part("M18 -141L34 -134Q37 -130 33 -125L21 -118L12 -126Z",honey,1.2) +
      part("M18 -128Q9 -126 3 -131Q0 -135 -3 -136Q-5 -135 -2 -130L2 -125L-6 -128Q-9 -128 -8 -126L1 -121Q7 -117 14 -119L21 -121Z",skin,1.25) +
      stroke("M2 -125l7 2m-6 0l6 2",.85)
    );
  }
  function princessTorso() {
    return (
      part("M-6 -204Q-4 -198 7 -201L13 -205Q21 -198 25 -190Q33 -179 27 -165Q23 -151 24 -135L20 -112Q4 -103 -16 -111Q-16 -130 -19 -146Q-25 -160 -22 -175Q-20 -190 -10 -196Z",jade,1.8) +
      part("M-7 -202Q-3 -195 8 -199L12 -203L17 -195Q4 -186 -7 -188L-17 -182Q-15 -193 -7 -202Z",honey,1.35) +
      stroke("M-8 -198Q0 -190 12 -198",1.25) +
      part("M13 -195Q23 -194 27 -183Q26 -161 8 -141L-12 -119L-18 -128Q-4 -148 7 -165Q16 -182 13 -195Z",red,1.4) +
      stroke("M17 -189Q20 -169 5 -152L-11 -132",1.35,honey) +
      part("M-14 -183Q-3 -182 -1 -172Q0 -159 -10 -151Q-17 -156 -20 -166Q-22 -176 -14 -183Z "+
        flowerCuts(-10,-167,4,.71),deepJade,1.1) +
      put(18,-150,cloud,97,.54) + put(15,-133,cloud,99,.52) +
      part("M-18 -129Q0 -124 22 -131L23 -119Q3 -111 -16 -116Z",honey,1.55) +
      stroke("M-15 -126Q0 -121 21 -128M-15 -119Q5 -114 20 -121",.95) +
      rosette(4,-123,.58,scarlet,honey) +
      part("M7 -118Q17 -117 17 -107L13 -93L9 -96L6 -91Q5 -103 7 -118ZM5 -117Q6 -107 1 -101L-1 -104L-5 -101Q-3 -112 3 -117Z",red,1.15) +
      disc(6,-116,2.9,honey)
    );
  }
  function fan() {
    const holes = [
      [-3,-22,6.9,1.35,61],[8,-22,5.8,1.3,-43],
      [-9,-35,9,1.7,56],[10,-36,9,1.75,-45],
      [-11,-48,11,1.75,52],[11,-49,11,1.9,-49],
      [-12,-62,10.3,1.8,48],[10,-63,10,1.8,-50],
      [-10,-75,8,1.5,50],[7,-77,7.5,1.5,-58],
      [-7,-87,5.8,1.35,49],[4,-88,4.7,1.15,-59]
    ].map(c=>almond(...c)).join(" ");
    const veins = stroke("M0 -9Q1 -39 -1 -61Q-2 -84 -5 -104M-1 -17Q-9 -22 -14 -31M2 -20Q13 -23 19 -34M-1 -31Q-15 -39 -22 -53M1 -36Q17 -42 23 -57M-1 -47Q-16 -56 -26 -72M1 -51Q13 -58 20 -74M-2 -62Q-17 -69 -23 -82M0 -64Q12 -73 15 -87M-3 -78Q-13 -83 -17 -91M-1 -82Q7 -89 7 -95",1.02);
    // The unequal, partly torn edges and long midrib are characteristic of banana leaves.
    return put(-64,-171,
      part("M-1.8 15Q0 18 1.8 15L2 -16L-2 -16Z",ochre,1.15) +
      part("M0 -13Q-11 -13 -14 -22Q-20 -30 -21 -39L-17 -37Q-25 -46 -26 -60L-20 -55Q-27 -63 -29 -76L-25 -74Q-24 -85 -18 -92Q-10 -100 -6 -107Q-5 -111 -6 -114Q4 -108 11 -97L9 -91L13 -95Q20 -86 21 -77L17 -74L22 -75Q26 -65 26 -54L22 -50L26 -51Q26 -39 20 -30Q14 -18 3 -13Z "+holes,lightJade,1.35) +
      veins +
      stroke("M-12 -27l-4 -3m6 1l-5 -5m5 -9l-8 -8m10 8l-8 -9m4 -8l-9 -9m11 8l-8 -9m6 -7l-8 -9m9 7l-6 -8m18 54l5 -6m-6 2l7 -8m-4 -6l7 -10m-8 7l6 -9m-3 -10l6 -9m-7 7l5 -9m-4 -7l4 -6",.83,"#596e4e") +
      stroke("M-1 -12Q2 -46 -2 -79Q-3 -94 -5 -104",1.8,honey) +
      stroke("M-2 11h4m-4 -4h4m-4 -22h4",.9),-39);
  }
  function princessArm(pose) {
    const lower =
      fan() +
      part("M-39 -147Q-47 -149 -53 -155L-63 -164L-63 -170L-57 -172Q-46 -166 -35 -158Q-30 -152 -35 -148Z",skin,1.55) +
      part("M-41 -149Q-49 -147 -58 -153Q-62 -159 -64 -162L-61 -164L-60 -169Q-50 -167 -39 -160Q-35 -155 -35 -151Z "+
        almond(-51,-158,4.5,1.45,37),honey,1.35) +
      part("M-58 -166Q-64 -165 -68 -170L-71 -174Q-74 -179 -73 -181Q-71 -182 -69 -178L-65 -176Q-67 -182 -65 -184Q-63 -183 -62 -178L-60 -176L-59 -177Q-56 -178 -57 -174L-55 -170Z",skin,1.3) +
      stroke("M-68 -174l4 3m-2 -6l4 3",.82) + pin(-36,-153,3.2);
    const upper =
      part("M3 -189Q-9 -196 -18 -183L-31 -164Q-36 -159 -40 -157Q-45 -146 -39 -139Q-35 -136 -35 -129Q-28 -134 -22 -134L-18 -130Q-14 -142 -13 -149Q-3 -163 5 -169Q11 -180 3 -189Z "+
        flowerCuts(-22,-154,4.2,.72),jade,1.7) +
      part("M-34 -160Q-38 -153 -36 -147L-32 -145Q-27 -146 -22 -141L-23 -134L-29 -136L-34 -132L-37 -138Q-44 -138 -44 -147Q-45 -155 -40 -160Z",scarlet,1.3) +
      stroke("M-40 -157Q-43 -147 -37 -142L-31 -140",1.2,honey) +
      put(-15,-172,cloud,-58,.64) +
      part("M-10 -190Q0 -197 8 -186Q11 -181 9 -176Q6 -179 4 -174Q0 -174 -3 -171Q-6 -175 -11 -173Q-12 -178 -16 -179Q-16 -185 -10 -190Z "+
        almond(-8,-183,3.7,1.25,-45)+" "+almond(2,-185,3.5,1.3,46),honey,1.35) +
      rotate(lower,pose.elbow,-36,-153,"elbow") + pin(-3,-182,3.5);
    return rotate(upper,pose.arm,-3,-182,"arm");
  }
  const princessFixed = princessSkirt();
  const princessUpper = princessHead() + princessBackSleeve() + princessTorso();

  function render(id, input = {}) {
    if (id !== "monkey" && id !== "princess") return "";
    const monkey = id === "monkey";
    const pose = { body: n(input.body), arm: n(input.arm), elbow: n(input.elbow) };
    const geometry = monkey ? monkeyRig : princessRig;
    const fixed = monkey ? monkeyFixed : princessFixed;
    const upper = monkey ? monkeyUpper + monkeyArm(pose) : princessUpper + princessArm(pose);
    const x = n(input.x, monkey ? 340 : 675), y = n(input.y, 415);
    return `<g data-shadow-puppet="${id}" transform="translate(${x} ${y})" stroke-linecap="round" stroke-linejoin="round">${rods(geometry,pose)}${dyed(fixed + rotate(upper,pose.body,...geometry.waist,"body"))}</g>`;
  }
  // Keep the live SVG tree intact while scrubbing or playing a performance.
  const liveParts = new WeakMap();
  function update(element, id, input = {}) {
    const monkey = id === "monkey";
    if (!element || (!monkey && id !== "princess")) return;
    let parts = liveParts.get(element);
    if (!parts || parts.id !== id || !element.contains(parts.figure)) {
      const figure = element.matches('[data-shadow-puppet="' + id + '"]')
        ? element : element.querySelector('[data-shadow-puppet="' + id + '"]');
      if (!figure) return;
      parts = {
        id, figure,
        body: figure.querySelector('[data-joint="body"]'),
        arm: figure.querySelector('[data-joint="arm"]'),
        elbow: figure.querySelector('[data-joint="elbow"]'),
        rods: figure.querySelectorAll('[data-puppet-rods] > path')
      };
      liveParts.set(element, parts);
    }
    const geometry = monkey ? monkeyRig : princessRig;
    const pose = { body: n(input.body), arm: n(input.arm), elbow: n(input.elbow) };
    const x = n(input.x, monkey ? 340 : 675), y = n(input.y, 415);
    const joint = (node, angle, [px,py]) => node.setAttribute("transform", `rotate(${angle} ${px} ${py})`);
    parts.figure.setAttribute("transform", `translate(${x} ${y})`);
    joint(parts.body,pose.body,geometry.waist);
    joint(parts.arm,pose.arm,geometry.shoulder);
    joint(parts.elbow,pose.elbow,geometry.elbow);
    rodPaths(geometry,pose).forEach((d,i) => parts.rods[i].setAttribute("d",d));
  }
  window.ShadowPuppets = Object.freeze({ render, update });
})();
