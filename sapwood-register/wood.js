(function (root) {
  'use strict';

  const TAU = Math.PI * 2;
  const angles = 1024;
  const cache = new WeakMap();

  function stringSeed(value) {
    let h = 2166136261;
    for (const c of value) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    return h >>> 0;
  }

  function stream(seed) {
    return () => {
      seed = seed + 0x6d2b79f5 | 0;
      let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  function clamp(value, min = 0, max = 1) {
    return Math.max(min, Math.min(max, value));
  }

  function smooth(value) {
    const t = clamp(value);
    return t * t * (3 - 2 * t);
  }

  // A tile of continuous, seeded grain supplies the fractured bark, the saw
  // marks and the microscopic pores. Each runs in its own coordinate system.
  function noiseTile(random) {
    const tile = new Float32Array(128 * 128);
    for (let i = 0; i < tile.length; i++) tile[i] = random();
    return (x, y) => {
      const i = Math.floor(x), j = Math.floor(y);
      const a = x - i, b = y - j;
      const l = i & 127, r = (i + 1) & 127;
      const top = (j & 127) << 7, bottom = ((j + 1) & 127) << 7;
      return (tile[top+l] * (1-a) + tile[top+r] * a) * (1-b)
        + (tile[bottom+l] * (1-a) + tile[bottom+r] * a) * b;
    };
  }

  function prepare(sample, width, height) {
    const random = stream(stringSeed(sample.id + '|' + sample.seed + '|' + sample.kind));
    const noise = noiseTile(random);
    const count = sample.years.length;
    const total = sample.years.reduce((sum, value) => sum + value, 0);
    const cumulative = [0], seasons = [];
    for (let i = 0; i < count; i++) {
      cumulative.push(cumulative[i] + sample.years[i] / total);
      seasons.push({ start: 0.47 + random() * 0.22, density: 0.81 + random() * 0.34,
        shade: (random() - 0.5) * 10 });
    }

    const phases = Array.from({ length: 12 }, () => random() * TAU);
    const originX = width * (0.60 + random() * 0.07);
    const originY = height * (0.46 + random() * 0.12);
    const rx = height * (0.72 + random() * 0.07);
    const ry = height * (0.50 + random() * 0.06);
    const tilt = -0.10 + random() * 0.12;
    const cos = Math.cos(tilt), sin = Math.sin(tilt);
    const measurement = Math.PI * (1.10 + random() * 0.14);

    function outline(theta) {
      return 0.064 * Math.sin(2*theta + phases[0])
        + 0.037 * Math.sin(3*theta + phases[1]) + 0.029 * Math.sin(5*theta + phases[2])
        + 0.019 * Math.cos(7*theta + phases[3]) + 0.007 * Math.sin(13*theta + phases[4]);
    }
    function bend(theta, fraction) {
      return 0.015 * Math.sin(5*theta + fraction*9.8 + phases[2]) * Math.sin(fraction*Math.PI)
        + 0.012 * Math.cos(3*theta - fraction*12.4 + phases[3])
        + 0.062 * Math.sin(theta + fraction * 3.9 + phases[5])
        + 0.018 * Math.sin(theta * 4 - fraction * 4.1 + phases[6])
        + 0.012 * Math.sin(theta * 8 + fraction * 5.1 + phases[7]);
    }

    // The measured transect preserves the supplied widths exactly. Away from
    // it, smooth eccentric growth bends the same annual boundaries.
    const reference = outline(measurement);
    const stride = count + 2;
    const rings = new Float32Array((angles + 1) * stride);
    for (let j = 0; j <= angles; j++) {
      const theta = j / angles * TAU;
      const shape = outline(theta) - reference;
      const row = j * stride;
      const tx = Math.cos(theta), ty = Math.sin(theta);
      let previous = 0;
      for (let i = 1; i <= count; i++) {
        const f = cumulative[i];
        const twist = 0.014 * Math.sin(f * 9 + phases[8]);
        const rim = outline(theta + twist) - outline(theta) - outline(measurement + twist) + reference;
        const nominal = f * (1 + shape + rim + bend(theta, f) - bend(measurement, f));
        const seasonAngle = phases[i % phases.length] + seasons[i-1].shade;
        const anomaly = 0.105 * (Math.sin(5*theta + seasonAngle) - Math.sin(5*measurement + seasonAngle))
          + 0.07 * (Math.cos(9*theta - seasonAngle) - Math.cos(9*measurement - seasonAngle));
        rings[row+i] = rings[row+i-1] + (nominal-previous)*(1 + 0.69*anomaly*smooth(f/0.36));
        previous = nominal;
      }
      const rough = noise(tx*22 + 61, ty*22 + 41) * 0.018
        + noise(tx*64 + 81, ty*64 + 23) * 0.012 + noise(tx*137, ty*137) * 0.009;
      rings[row+count+1] = rings[row+count] + 0.036 + rough
        + 0.042 * noise(tx*5, ty*5 + 13);
    }

    const checks = [];
    const principal = phases[9];
    checks.push({ angle: principal, start: 0.02, end: 1.036, width: 0.0095, wobble: random()*8 });
    checks.push({ angle: principal + 2.26 + random()*0.67, start: 0.025, end: 0.42 + random()*0.27,
      width: 0.0047, wobble: random()*8 });
    for (let i = 0; i < 9; i++) {
      checks.push({ angle: principal + (i + random()*0.6) / 9 * TAU,
        start: 0.51 + random()*0.42, end: 1.018 + random()*0.020,
        width: 0.0015 + random()*0.005, wobble: random()*8 });
    }

    const warmth = (random() - 0.5) * 10;
    const tone = sample.kind === 'cedar' ? [168, 96, 53] :
      sample.kind === 'larch' ? [163, 111, 67] : [179, 128, 78];
    return { count, seasons, width, height, rings, stride, originX, originY, rx, ry,
      cos, sin, measurement, noise, warmth, tone, phases, checks };
  }

  function radiusAt(model, position, boundary) {
    const j = Math.floor(position);
    const a = position-j;
    const p = j*model.stride + boundary;
    return model.rings[p] + a*(model.rings[p + model.stride] - model.rings[p]);
  }

  function angleIndex(theta) {
    return ((theta / TAU) % 1 + 1) % 1 * angles;
  }

  function grainRadius(m, x, y, radius, theta, cambium) {
    const edgeWeight = smooth(radius / 0.1) * smooth((cambium-radius)/0.05);
    const transectWeight = Math.min(1, Math.abs(Math.sin(theta-m.measurement))*8);
    const ripple = (m.noise(x*12,y*12)-0.5)*0.011 + (m.noise(x*37,y*37)-0.5)*0.0046;
    return radius + ripple * edgeWeight * transectWeight;
  }

  function ringForRadius(m, angle, radius) {
    let low = 1, high = m.count;
    while (low < high) {
      const middle = (low+high) >> 1;
      if (radius <= radiusAt(m,angle,middle)) high = middle;
      else low = middle + 1;
    }
    return low;
  }

  function ringAt(canvas, px, py) {
    const plate = cache.get(canvas);
    if (!plate || !Number.isFinite(px) || !Number.isFinite(py)
      || px < 0 || py < 0 || px >= canvas.width || py >= canvas.height) return null;
    const m = plate.model;
    if (m.width !== canvas.width || m.height !== canvas.height) return null;
    const wx = px - m.originX, wy = py - m.originY;
    const x = (wx*m.cos + wy*m.sin) / m.rx, y = (-wx*m.sin + wy*m.cos) / m.ry;
    const theta = Math.atan2(y,x), angle = angleIndex(theta);
    const radius = Math.sqrt(x*x+y*y);
    const cambium = radiusAt(m,angle,m.count);
    if (radius > cambium) return null;
    return ringForRadius(m,angle,grainRadius(m,x,y,radius,theta,cambium)) - 1;
  }

  function photo(target, m) {
    const { width, height, count, seasons, noise } = m;
    const im = target.createImageData(width, height), pixels = im.data;
    for (let y = 0, i = 0; y < height; y++) {
      for (let x = 0; x < width; x++, i += 4) {
        const wx = (x+0.5-m.originX), wy = (y+0.5-m.originY);
        const xx = (wx*m.cos + wy*m.sin) / m.rx;
        const yy = (-wx*m.sin + wy*m.cos) / m.ry;
        const theta = Math.atan2(yy, xx);
        const angle = angleIndex(theta);
        const rad = Math.sqrt(xx*xx + yy*yy);
        const cambium = radiusAt(m,angle,count);
        const barkEdge = radiusAt(m,angle,count+1);
        const lx = x / height, ly = y / height;
        let red, green, blue;
        if (rad > barkEdge) {
          // The dark sidewall and contact shadow share the irregular silhouette
          // of the photographed surface and fall below and slightly right of it.
          const sx = xx - 0.019, sy = yy - 0.070;
          const sideRad = Math.sqrt(sx*sx + sy*sy);
          const edge = radiusAt(m, angleIndex(Math.atan2(sy,sx)), count+1);
          const depth = sideRad - edge;
          if (depth <= 0) {
            const fibre = noise(angle*0.29, rad*8)*22 + noise(angle*0.94,rad*45)*24;
            const shade = 0.65 + 0.25*clamp(-depth*21);
            red = (26+fibre)*shade; green = (22+fibre*0.76)*shade; blue = (15+fibre*0.56)*shade;
          } else {
            const grain = noise(lx*185,ly*185)*3.7 + noise(lx*19,ly*19)*2.2;
            const wash = 4*noise(lx*2.8-17,ly*2.8) + 3*(1-ly);
            const shadow = 12*Math.exp(-depth*13);
            red = 20+grain+wash-shadow; green = 32+grain+wash-shadow; blue = 27+grain+wash-shadow;
          }
        } else if (rad > cambium) {
          const t = (rad-cambium) / (barkEdge-cambium);
          const along = angle / angles * 530;
          const grain = noise(along*1.7, t*13);
          const blocks = noise(along*0.12, t*3.4 + noise(along*0.035, 9)*3.9);
          const scurf = noise(along*0.82, t*6 + noise(along*0.65,18)*3);
          const ridge = Math.max(0, (scurf-0.45)*1.8);
          const fissure = smooth((blocks-0.42)*4.3);
          const split = along*0.32 + (noise(along*0.09,t*3)-0.5)*0.52;
          const gap = Math.min(split-Math.floor(split),1-split+Math.floor(split));
          const cleft = (1-smooth(gap/0.135)) * smooth(t/0.38);
          const flake = (noise(along*2.3,t*21)-0.5)*26;
          const cambiumGlow = 38*Math.exp(-t*17) + flake - 29*cleft;
          const shade = (1-0.20*t) * (0.94-yy*0.14);
          red = (55 + ridge*64 + grain*24 - fissure*25 + cambiumGlow)*shade;
          green = (38 + ridge*48 + grain*19 - fissure*19 + cambiumGlow*0.85)*shade;
          blue = (25 + ridge*31 + grain*14 - fissure*12 + cambiumGlow*0.55)*shade;
        } else {
          const grainRad = grainRadius(m,xx,yy,rad,theta,cambium);
          const ring = ringForRadius(m,angle,grainRad);
          const outer = radiusAt(m,angle,ring), inner = radiusAt(m,angle,ring-1);
          const span = Math.max(outer-inner, 0.0001);
          const f = clamp((grainRad-inner)/span);
          const age = rad/cambium;
          const season = seasons[ring-1];
          const variegation = noise(xx*13 + 20, yy*13);
          const fog = noise(xx*2.4+63,yy*2.4+21) + 0.43*noise(xx*6.3,yy*6.3);
          const fleck = noise(lx*291+21,ly*291-42);
          const end = season.start + 0.19*(variegation-0.5);
          const late = smooth((f-end)/(1-end)) * season.density;
          const margin = Math.exp(-Math.pow((1-f)/(0.08+0.12/(1+span*m.ry)),2));
          const early = (1-f)*Math.exp(-f*2)*5;
          const redwood = 0.57+0.50*noise(xx*5.8,yy*5.8+34);
          const dark = redwood*(42*late + margin*12);
          const sap = smooth((age - 0.66 - (fog-0.65)*0.19)/0.32);
          const ringTint = season.shade + (variegation-0.5)*12;
          // Long medullary rays interrupt the much shorter tracheid files.
          const twist = 1.25*noise(xx*5.6,yy*5.6);
          const rays = noise(angle*0.64 + twist, rad*4.5+31);
          const longRay = Math.max(0, rays-0.71)*92 - Math.max(0,0.31-rays)*63;
          const shortRays = noise(angle*1.76 + twist*1.7, rad*32);
          const ray = (longRay + (shortRays-0.5)*21) * smooth(rad/0.19);
          const cells = noise(angle*1.21 + variegation, grainRad*847);
          const pore = Math.max(0,0.42-cells)*49*(0.6+0.4*f);
          const micro = (fleck-0.5)*14 + (cells-0.5)*12;
          const annualFibres = (noise(angle*0.026 + 5.1,f*13 + 3.1*variegation)-0.5)*16;
          const sawCoord = (lx*0.82 + ly*0.54)*468 + Math.sin(lx*3.4)*0.8;
          const chatter = (noise(sawCoord,lx*3.4)-0.5)*11
            + Math.max(0,noise(sawCoord*0.32,ly*2.3)-0.77)*25;
          const stain = (fog-0.72)*39 + (noise(xx*4.5-51,yy*4.5)-0.5)*16;
          const pith = Math.max(0,1-rad/0.015) * 47;
          const curl = 0.3*variegation + 0.18*noise(xx*19,yy*19);
          const duct = noise(angle*0.38 + 13.2*curl, 40.4*age + 2.1*curl);
          const resin = Math.max(0,duct-0.69)*86*(0.3+0.7*f);
          const weather = smooth((noise(xx*5.7+13,yy*5.7+16) - 0.44)*3)
            * smooth((age - 0.73)/0.22);
          const edgeLight = -8*smooth((age-0.86)/0.14) + 4*weather;
          const light = stain + edgeLight - resin - yy*14 - xx*5.5 + ringTint + early + ray - pore + micro
            + chatter + annualFibres - pith - 5*smooth((age-0.95)/0.05);
          red = m.tone[0] + 35*sap + m.warmth + light - dark*0.91;
          green = m.tone[1] + 46*sap + m.warmth*0.28 + light*0.92 - dark;
          blue = m.tone[2] + 41*sap + light*0.75 - dark*0.71;
          const illumination = 1.065 - 0.146*smooth((xx+0.50)/1.57) - 0.057*smooth((yy+0.32)/1.3);
          red = red*illumination - weather*7;
          green = green*illumination + weather*1.5;
          blue = blue*illumination + weather*6;
        }
        pixels[i] = red; pixels[i+1] = green; pixels[i+2] = blue; pixels[i+3] = 255;
      }
    }
    target.putImageData(im, 0, 0);
  }

  function point(m, theta, rad) {
    const dx = Math.cos(theta) * rad * m.rx;
    const dy = Math.sin(theta) * rad * m.ry;
    return [m.originX + dx*m.cos - dy*m.sin, m.originY + dx*m.sin + dy*m.cos];
  }

  function drawChecks(ctx, m) {
    for (const check of m.checks) {
      const steps = Math.max(12, Math.ceil(95 * (check.end-check.start)));
      const left = [], right = [];
      for (let j = 0; j <= steps; j++) {
        const t = j/steps, r = check.start + t*(check.end-check.start);
        const curl = Math.sin(r*11 + check.wobble)*0.031 + Math.sin(r*35+check.wobble)*0.011;
        const theta = check.angle + curl + (m.noise(r*65,check.wobble)-0.5)*0.026;
        const edge = radiusAt(m,angleIndex(theta),m.count);
        const p = point(m,theta,r*edge);
        const taper = check.end < 1 ? Math.sin(Math.PI*t) : t*0.76;
        const scale = m.height * check.width * (0.025 + taper) * (0.35 + m.noise(r*57,3.9))
          * (0.5 + 0.38*m.noise(r*17,6.9));
        const normalX = -Math.sin(theta), normalY = Math.cos(theta);
        left.push([p[0]-scale*normalX, p[1]-scale*normalY]);
        right.push([p[0]+scale*normalX, p[1]+scale*normalY]);
      }
      ctx.beginPath();
      left.forEach(([x,y],i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
      for (let i=right.length-1; i>=0; i--) ctx.lineTo(right[i][0],right[i][1]);
      ctx.closePath();
      ctx.fillStyle = '#2a1b11ed';
      ctx.fill();
      ctx.beginPath();
      right.forEach(([x,y],i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
      ctx.strokeStyle = '#ffdda25e';
      ctx.lineWidth = Math.max(0.46, m.height*0.0015);
      ctx.stroke();
    }
  }

  function marker(ctx, m, index) {
    if (!Number.isInteger(index) || index < 0 || index >= m.count) return;
    const theta = m.measurement;
    const pos = angleIndex(theta);
    const outer = radiusAt(m,pos,index+1), inner = radiusAt(m,pos,index);
    const arc = clamp(0.11 / Math.max(outer,0.05),0.16,0.68);
    const pen = Math.max(0.85,m.height*0.0032);
    const ink = '#263629', paper = '#f7f5d7';
    // A fine spoke points to the measured pair of boundaries. The short arc
    // identifies the outer edge, while the two ticks bracket the year's wood.
    const start = point(m,theta,0), end = point(m,theta,outer);
    const near = point(m,theta,inner);
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(start[0],start[1]);
    ctx.lineTo(end[0],end[1]);
    ctx.setLineDash([pen*1.3,pen*3.2]);
    ctx.strokeStyle = '#344030bc';
    ctx.lineWidth = pen;
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.beginPath();
    for (let j=0; j<=28; j++) {
      const t = theta + (j/28*2-1)*arc;
      const p = point(m,t,radiusAt(m,angleIndex(t),index+1));
      if (j) ctx.lineTo(p[0],p[1]); else ctx.moveTo(p[0],p[1]);
    }
    ctx.moveTo(near[0],near[1]);
    ctx.lineTo(end[0],end[1]);
    const nx = -Math.sin(theta)*pen*3, ny = Math.cos(theta)*pen*3;
    ctx.moveTo(near[0]-nx,near[1]-ny);
    ctx.lineTo(near[0]+nx,near[1]+ny);
    ctx.strokeStyle = ink;
    ctx.lineWidth = pen*3.3;
    ctx.stroke();
    ctx.strokeStyle = paper;
    ctx.lineWidth = pen*1.2;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(end[0],end[1],pen*2.8,0,TAU);
    ctx.fillStyle = '#ecf2c7';
    ctx.fill();
    ctx.strokeStyle = ink;
    ctx.lineWidth = pen*1.3;
    ctx.stroke();
  }

  function draw(canvas, sample, selectedIndex) {
    const width = canvas.width, height = canvas.height;
    if (!width || !height || !sample || !sample.years || !sample.years.length) return;
    const key = [sample.id, sample.seed, sample.kind, sample.years.join(','), width, height].join('|');
    let plate = cache.get(canvas);
    if (!plate || plate.key !== key) {
      const surface = typeof OffscreenCanvas === 'function' ? new OffscreenCanvas(width, height)
        : canvas.ownerDocument.createElement('canvas');
      surface.width = width;
      surface.height = height;
      const context = surface.getContext('2d');
      const model = prepare(sample, width, height);
      photo(context, model);
      drawChecks(context, model);
      plate = { key, surface, model };
      cache.set(canvas, plate);
    }
    const ctx = canvas.getContext('2d');
    ctx.save();
    ctx.setTransform(1,0,0,1,0,0);
    ctx.drawImage(plate.surface,0,0);
    marker(ctx,plate.model,selectedIndex);
    ctx.restore();
  }

  root.WoodPlate = { draw, ringAt };
  if (typeof module === 'object' && module.exports) module.exports = root.WoodPlate;
})(typeof globalThis !== 'undefined' ? globalThis : window);
