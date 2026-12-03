// Parameterize each supporting line by signed distance along its tangent.
// Intersect all one-dimensional inequalities to obtain the actual facet interval.
const RAD = Math.PI / 180;
const ANGLE_EPS = 1e-12;
const LENGTH_EPS = 1e-11;

function prepare(rows) {
  if (!Array.isArray(rows) || rows.length < 3 || rows.length > 64)
    throw Error('Supply between 3 and 64 directed edges.');
  const data = rows.map((row, index) => {
    if (!row || !Number.isFinite(row.angle) || !Number.isFinite(row.energy) ||
        row.energy <= 0 || typeof row.family !== 'string' || !row.family.trim())
      throw Error('Each row needs a finite angle, positive energy and family name.');
    const angle = ((row.angle % 360) + 360) % 360;
    return {index, angle, energy:row.energy, family:row.family.trim(),
      nx:Math.cos(angle * RAD), ny:Math.sin(angle * RAD)};
  });
  const sorted = [...data].sort((a,b) => a.angle - b.angle);
  const gaps = sorted.map((r,i) => (sorted[i+1]?.angle ?? sorted[0].angle + 360) - r.angle);
  if (Math.max(...gaps) >= 180 - 1e-9)
    throw Error('Unbounded or ill-conditioned directions. Every cyclic angular gap must be below 180° by more than 1e−9°.');
  return data;
}

export function shape(rows) {
  const data = prepare(rows);
  const scale = Math.min(...data.map(r => r.energy));
  const limit = Math.max(...data.map(r => r.energy)) / scale;
  if (limit > 1e10 || scale < 1e-100 || scale * limit > 1e100)
    throw Error('Supported energy range is 1e−100 to 1e100, with within-case ratio at most 1e10.');
  const faces = data.map(r => {
    const h = r.energy / scale;
    let lo = -Infinity, hi = Infinity;
    for (const other of data) {
      if (other.index === r.index) continue;
      const dot = r.nx * other.nx + r.ny * other.ny;
      const cross = r.nx * other.ny - r.ny * other.nx;
      if (Math.abs(cross) <= ANGLE_EPS) {
        if (dot > 0 && (r.energy > other.energy ||
            (r.energy === other.energy && other.index < r.index))) return { ...r, length:0 };
        continue;
      }
      const bound = (other.energy / scale - h * dot) / cross;
      if (cross > 0) hi = Math.min(hi, bound);
      else lo = Math.max(lo, bound);
    }
    const tol = LENGTH_EPS * Math.max(1, h, Math.abs(lo), Math.abs(hi));
    if (hi - lo <= tol) return { ...r, length:0 };
    const point = t => [(h*r.nx - t*r.ny)*scale, (h*r.ny + t*r.nx)*scale];
    return {...r, length:(hi-lo)*scale, start:point(lo), end:point(hi)};
  });
  const active = faces.filter(r => r.length > 0).sort((a,b) => a.angle - b.angle);
  if (active.length < 3) throw Error('Resolved polygon has fewer than three edges.');
  const vertices = active.map(r => r.start);
  // The origin is strictly inside, so each triangular contribution is positive.
  const area = active.reduce((sum,r) => sum + r.energy*r.length/2, 0);
  const perimeter = active.reduce((sum,r) => sum+r.length, 0);
  return {vertices, faces, area, perimeter, active:active.map(r=>r.index)};
}

function familyName(name) {
  if (typeof name !== 'string' || !name.trim()) throw Error('Supply a nonempty family name.');
  return name.trim();
}

export function at(rows, family, factor) {
  family = familyName(family);
  if (!Number.isFinite(factor) || factor <= 0) throw Error('Multiplier must be finite and positive.');
  if (!rows.some(r=>r.family?.trim() === family)) throw Error('Unknown sweep family.');
  return shape(rows.map(r => r.family?.trim() === family ? {...r,energy:r.energy*factor} : r));
}

export function sweep(rows, family, low=0.5, high=1.7, steps=48) {
  if (!(low > 0 && Number.isFinite(high) && high > low && Number.isInteger(steps) && steps >= 2 && steps <= 1000))
    throw Error('Choose finite, increasing positive sweep bounds and 2–1000 intervals.');
  family = familyName(family);
  const sample = x => {
    const s = at(rows, family, x);
    return {x, count:s.active.length, active:s.active.join(','), area:s.area,
      selectedLength:s.faces.reduce((v,r)=>v+(r.family===family?r.length:0),0),
      perimeter:s.perimeter};
  };
  const points = Array.from({length:steps+1},(_,i) => sample(low+(high-low)*i/steps));
  const brackets = [];
  for (let i=1;i<points.length;i++) {
    let a = points[i-1], b = points[i];
    if (a.active === b.active) continue;
    for (let k=0;k<45 && b.x-a.x > 1e-10*Math.max(1,b.x);k++) {
      const mid = sample((a.x+b.x)/2);
      if (mid.active === a.active) a=mid; else b=mid;
    }
    brackets.push({low:a.x,high:b.x,from:a.active,to:b.active});
  }
  return {points,brackets};
}
