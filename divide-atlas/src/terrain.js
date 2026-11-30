/* Bedrock, valley profiles and an incisable saddle for the three atlas plates. */
(function (root) {
  "use strict";

  const w = 149;
  const h = 105;
  const plates = [
    {
      id: "twin-creek", name: "双溪垭口", en: "Twin Creek Pass",
      description: "两条溪流隔着一道低鞍。北来的支谷在垭口西侧转弯，东坡的沟头已逼近谷底。",
      outletNames: ["青岚溪", "赤石河"], maxDepth: 150, exampleDepth: 110
    },
    {
      id: "basalt-rim", name: "熔岩台缘", en: "Basalt Rim",
      description: "弧形台缘围住浅盆，溪水沿东北缺口流出。南缘另一条短沟正切入坚硬的岩坎。",
      outletNames: ["白崖河", "乌石涧"], maxDepth: 165, exampleDepth: 135
    },
    {
      id: "folded-valley", name: "褶皱纵谷", en: "Folded Valley",
      description: "层状岩脊之间，长谷向东南倾斜。脊线另一侧的河流向西流，头部与长谷只隔一处山口。",
      outletNames: ["长汀河", "回川"], maxDepth: 135, exampleDepth: 112
    }
  ];

  // Each surveyed line follows a valley floor. Knots give column, row and
  // elevation in metres. Shared knots are confluences or former spillways.
  const surveys = [
    {
      seed: 21, cellSize: 85, banks: 14.8, pass: [77,64], width: [8,6],
      source: [66,30], outlets: [[11,80],[137,87]],
      lines: [
        [[42,2,1048],[50,10,955],[53,18,895],[62,23,850],[66,30,798],[62,38,761],[64,48,700],[71,55,663],[69,63,632]],
        [[69,63,632],[64,66,648],[57,67,631],[53,72,593],[46,73,554],[39,70,526],[32,75,476],[23,76,433],[17,79,407],[11,80,371]],
        [[69,63,632],[73,63,655],[77,64,703],[82,66,677],[87,66,640],[93,70,607],[98,70,568],[104,76,530],[113,77,482],[123,83,438],[131,83,409],[137,87,368]],
        [[81,4,1103],[79,15,977],[82,23,930],[76,30,877],[73,41,774],[64,48,700]],
        [[92,12,1096],[89,23,968],[82,23,930]],
        [[36,31,994],[43,33,916],[49,40,837],[58,44,763],[64,48,700]],
        [[46,23,998],[48,30,942],[43,33,916]],
        [[4,28,910],[11,36,837],[15,50,734],[24,55,669],[29,63,588],[39,70,526]],
        [[23,36,876],[22,46,786],[24,55,669]],
        [[5,65,602],[14,66,556],[23,76,433]],
        [[32,99,792],[33,90,659],[41,81,590],[46,73,554]],
        [[64,101,884],[59,89,748],[58,79,690],[53,72,593]],
        [[114,5,1045],[112,16,952],[117,25,883],[114,37,827],[105,47,746],[108,55,680],[102,62,622],[98,70,568]],
        [[96,26,951],[99,34,867],[99,40,801],[105,47,746]],
        [[134,21,906],[130,32,818],[121,37,758],[118,46,710],[108,55,680]],
        [[148,52,792],[138,56,704],[133,65,637],[126,68,578],[123,83,438]],
        [[89,101,825],[87,92,760],[94,83,650],[104,76,530]],
        [[117,103,697],[116,94,610],[123,83,438]]
      ]
    },
    {
      seed: 94, cellSize: 110, banks: 16.2, pass: [76,58], width: [7,8],
      source: [34,44], outlets: [[134,16],[121,90]],
      lines: [
        [[4,33,913],[13,38,851],[22,37,816],[29,40,783],[34,44,755],[44,45,728],[51,41,701],[58,41,681],[66,46,657],[73,46,641],[80,48,628]],
        [[80,48,628],[83,42,649],[88,38,638],[96,35,603],[99,28,565],[107,25,533],[116,26,482],[124,20,427],[134,16,376]],
        [[80,48,628],[78,52,656],[76,58,720],[80,64,680],[85,66,626],[91,71,565],[98,72,520],[102,79,462],[114,83,402],[121,90,349]],
        [[16,12,979],[21,20,886],[32,24,846],[36,32,788],[44,45,728]],
        [[47,8,984],[42,18,907],[38,22,876],[32,24,846]],
        [[62,12,987],[59,23,858],[65,29,807],[62,36,740],[58,41,681]],
        [[4,70,900],[15,65,836],[23,67,798],[34,61,759],[41,53,740],[44,45,728]],
        [[36,81,890],[34,73,824],[34,61,759]],
        [[83,2,862],[85,12,765],[92,18,690],[92,24,630],[99,28,565]],
        [[109,2,747],[111,10,646],[107,18,601],[107,25,533]],
        [[115,50,761],[113,42,668],[117,33,581],[116,26,482]],
        [[144,42,708],[134,36,607],[132,27,527],[124,20,427]],
        [[34,100,829],[46,89,721],[56,87,652],[65,78,608],[75,79,548],[85,76,508],[92,78,492],[102,79,462]],
        [[49,65,819],[55,72,714],[65,78,608]],
        [[79,104,707],[80,94,621],[86,90,550],[92,78,492]],
        [[147,60,825],[136,62,737],[131,69,661],[117,72,530],[114,83,402]],
        [[140,84,615],[131,81,527],[121,90,349]]
      ]
    },
    {
      seed: 163, cellSize: 75, banks: 17.4, pass: [92,67], width: [7,7],
      source: [53,32], outlets: [[138,86],[13,61]],
      lines: [
        [[15,4,1180],[23,15,1075],[34,19,1014],[42,26,943],[53,32,889],[65,39,826],[72,45,790],[81,47,755],[88,53,710],[96,58,686]],
        [[96,58,686],[102,57,704],[108,60,685],[113,66,642],[121,68,594],[125,75,543],[132,79,490],[138,86,439]],
        [[96,58,686],[95,62,708],[92,67,755],[89,71,711],[83,73,654],[78,71,616],[73,75,588],[62,73,526],[51,68,475],[42,69,440],[34,66,407],[25,66,370],[18,63,345],[13,61,315]],
        [[42,0,1156],[46,8,1062],[57,15,1009],[61,21,954],[65,24,928],[65,33,864],[65,39,826]],
        [[65,1,1146],[66,12,1011],[65,24,928]],
        [[7,20,1135],[17,25,1051],[22,32,997],[34,37,956],[44,37,929],[53,32,889]],
        [[31,46,1090],[43,47,1021],[52,49,952],[60,46,895],[65,39,826]],
        [[81,3,1130],[86,14,1006],[96,22,932],[101,31,869],[106,37,815],[106,44,764],[111,53,717],[108,60,685]],
        [[124,9,1042],[121,21,926],[124,34,835],[121,47,752],[114,53,708],[108,60,685]],
        [[146,39,917],[142,50,815],[138,58,735],[132,61,679],[121,68,594]],
        [[145,66,677],[141,72,591],[132,79,490]],
        [[4,33,707],[7,41,575],[14,48,481],[13,61,315]],
        [[23,39,798],[26,46,697],[33,53,593],[39,57,539],[42,63,486],[42,69,440]],
        [[50,103,790],[46,92,684],[37,87,595],[32,78,515],[25,66,370]],
        [[81,103,844],[75,96,747],[63,89,673],[56,82,598],[51,68,475]],
        [[108,102,845],[99,92,748],[88,85,680],[81,81,642],[73,75,588]],
        [[132,103,684],[129,94,615],[132,88,520],[138,86,439]]
      ]
    }
  ];

  function spline(a, b, c, d, t) {
    return b + 0.5 * t * (c - a + t * (2*a - 5*b + 4*c - d + t * (3*b - a - 3*c + d)));
  }

  function valleyBlocks(lines) {
    const samples = [];
    for (const line of lines) {
      for (let i = 0; i < line.length - 1; i++) {
        const a = line[Math.max(0, i-1)], b = line[i], c = line[i+1];
        const d = line[Math.min(line.length-1, i+2)];
        const n = Math.ceil(Math.hypot(c[0]-b[0], c[1]-b[1]) * 1.7);
        for (let j = 0; j < n; j++) {
          const t = j/n;
          samples.push([spline(a[0],b[0],c[0],d[0],t),
                        spline(a[1],b[1],c[1],d[1],t),
                        b[2] + (c[2]-b[2])*t]);
        }
      }
      samples.push(line[line.length-1]);
    }
    // Nearby points share a block. Its lowest bed and bounding rectangle
    // give a lower bound on every hillside profile contributed by the block.
    const blocks = new Map();
    for (const [x, y, z] of samples) {
      const key = Math.floor(x/8) + "," + Math.floor(y/8);
      let block = blocks.get(key);
      if (!block) {
        block = {x0:x, x1:x, y0:y, y1:y, z, points:[]};
        blocks.set(key, block);
      }
      block.x0 = Math.min(block.x0, x);
      block.x1 = Math.max(block.x1, x);
      block.y0 = Math.min(block.y0, y);
      block.y1 = Math.max(block.y1, y);
      block.z = Math.min(block.z, z);
      block.points.push(x, y, z);
    }
    return Array.from(blocks.values());
  }

  function hash(x, y, seed) {
    let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 69069);
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
  }

  function smooth(t) { return t*t*(3-2*t); }
  function noise(x, y, seed) {
    const i = Math.floor(x), j = Math.floor(y);
    const u = smooth(x-i), v = smooth(y-j);
    const a = hash(i,j,seed), b = hash(i+1,j,seed);
    const c = hash(i,j+1,seed), d = hash(i+1,j+1,seed);
    return (a+(b-a)*u)*(1-v) + (c+(d-c)*u)*v;
  }

  const cache = [];
  function build(index) {
    const survey = surveys[index], seed = survey.seed;
    const blocks = valleyBlocks(survey.lines);
    const heights = new Float64Array(w*h);
    const cuts = new Float64Array(w*h);

    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        // Texture modifies the hillsides and pinches or widens the valleys.
        // Its amplitude vanishes at the thalweg, preserving tributary junctions.
        const regional = noise(x/30, y/30, seed);
        const spur = noise(x/9, y/9, seed+1);
        const detail = noise(x/4, y/4, seed+2);
        const grain = noise(x/2, y/2, seed+3);
        const fold = 0.5 + 0.5*Math.cos((y-0.5*x)/3.1 + 2*regional);
        const rim = Math.hypot((x-44)/38, (y-42)/30) - 1;
        const relief = index === 1 ? 10*Math.exp(-12*rim*rim) : index === 2 ? 8*fold : 3*spur;
        const slope = survey.banks*(0.64 + 0.38*regional + 0.37*spur + 0.19*detail) + relief;
        let lowest = Infinity;
        for (const block of blocks) {
          const dx = Math.max(0, block.x0-x, x-block.x1);
          const dy = Math.max(0, block.y0-y, y-block.y1);
          const nearest = Math.sqrt(dx*dx + dy*dy);
          if (block.z + nearest*(slope + 0.08*nearest) >= lowest) continue;
          const points = block.points;
          for (let j = 0; j < points.length; j += 3) {
            const sx = x-points[j], sy = y-points[j+1];
            const distance = Math.sqrt(sx*sx + sy*sy);
            const rise = distance*(slope + 0.08*distance);
            lowest = Math.min(lowest, points[j+2] + rise);
          }
        }
        const i = y*w+x;
        heights[i] = lowest + 2.8*(grain-0.5);
        const u = (x-survey.pass[0])/survey.width[0];
        const v = (y-survey.pass[1])/survey.width[1];
        cuts[i] = Math.exp(-0.5*(u*u+v*v));
      }
    }
    return {heights, cuts};
  }

  function make(index = 0, depth = 0) {
    const survey = surveys[index];
    if (!survey) throw new RangeError("Unknown terrain plate");
    const base = cache[index] || (cache[index] = build(index));
    const metres = Math.max(0, Math.min(plates[index].maxDepth, Number(depth) || 0));
    const heights = base.heights.slice();
    if (metres) {
      for (let i = 0; i < heights.length; i++) heights[i] -= metres*base.cuts[i];
    }
    const toIndex = ([x,y]) => y*w + x;
    return {w, h, heights, outlets: survey.outlets.map(toIndex),
            pass: toIndex(survey.pass), source: toIndex(survey.source), cellSize: survey.cellSize};
  }

  const api = {plates, make};
  root.Terrain = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(globalThis);
