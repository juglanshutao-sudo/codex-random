// Dimensions are millimetres. Local panel coordinates follow the two increasing world axes.
export const sides = ['Left', 'Right', 'Front', 'Back', 'Base', 'Lid'];

function divisions(interior, fingers, thickness) {
  const pitch = interior / fingers;
  return [0, ...Array.from({length: fingers + 1}, (_, i) => thickness + i * pitch),
          interior + 2 * thickness];
}

// A face owns its middle, alternating segments along each two-face seam,
// and exactly those corner cubes assigned to its normal axis.
function owns(axis, uAxis, vAxis, i, j, nx, ny) {
  const uEdge = i === 0 || i === nx - 1;
  const vEdge = j === 0 || j === ny - 1;
  if (uEdge && vEdge) return axis === 0;
  if (uEdge) return (axis < uAxis) === ((j - 1) % 2 === 0);
  if (vEdge) return (axis < vAxis) === ((i - 1) % 2 === 0);
  return true;
}

function contour(axis, uAxis, vAxis, xs, ys) {
  const nx = xs.length - 1, ny = ys.length - 1;
  const inside = (i, j) => i >= 0 && j >= 0 && i < nx && j < ny && owns(axis, uAxis, vAxis, i, j, nx, ny);
  const stride = nx + 1, edges = new Map();
  const edge = (i,j,k,l) => edges.set(i + j*stride, k + l*stride);
  for (let j=0;j<ny;j++) for (let i=0;i<nx;i++) {
    if (!inside(i,j)) continue;
    if (!inside(i,j-1)) edge(i,j,i+1,j);
    if (!inside(i+1,j)) edge(i+1,j,i+1,j+1);
    if (!inside(i,j+1)) edge(i+1,j+1,i,j+1);
    if (!inside(i-1,j)) edge(i,j+1,i,j);
  }
  const start = edges.keys().next().value, points = [];
  let at = start;
  do {
    points.push([xs[at % stride], ys[Math.floor(at / stride)]]);
    at = edges.get(at);
    if (at === undefined || points.length > edges.size) throw new Error('Open panel boundary');
  } while (at !== start);
  if (points.length !== edges.size) throw new Error('Disconnected panel');
  return points.filter(([x,y],i) => {
    const a=points[(i+points.length-1)%points.length], b=points[(i+1)%points.length];
    return !(a[0]===x && b[0]===x || a[1]===y && b[1]===y);
  });
}

// Each axis-aligned corner is the intersection of its two outward-offset lines.
export function offset(points, amount) {
  if (!Number.isFinite(amount)) throw new Error('Non-finite offset');
  return points.map(([x,y],i) => {
    const a=points[(i+points.length-1)%points.length], b=points[(i+1)%points.length];
    return [x + amount*(Math.sign(y-a[1])+Math.sign(b[1]-y)),
            y - amount*(Math.sign(x-a[0])+Math.sign(b[0]-x))];
  });
}

export function design({width, depth, height, thickness, kerf, fingers}) {
  const dims=[width,depth,height];
  if (dims.some(v=>!Number.isFinite(v) || v<5 || v>2000) ||
      !Number.isFinite(thickness) || thickness<0.3 || thickness>50 ||
      !Number.isFinite(kerf) || kerf<0 || kerf>=thickness ||
      !Number.isInteger(fingers) || fingers<3 || fingers>51 || fingers%2!==1) {
    throw new Error('Use inner sizes 5–2000 mm, thickness 0.3–50 mm, kerf below thickness, and an odd 3–51 segments.');
  }
  if (dims.some(v=>v/fingers<=kerf)) throw new Error('Segment width must exceed the cutting kerf.');
  const grids=dims.map(v=>divisions(v,fingers,thickness));
  return sides.map((name,n)=>{
    const axis=Math.floor(n/2);
    const [uAxis,vAxis]=[0,1,2].filter(a=>a!==axis);
    const nominal=contour(axis,uAxis,vAxis,grids[uAxis],grids[vAxis]);
    return {name,axis,high:Boolean(n%2),uAxis,vAxis,nominal,cut:offset(nominal,kerf/2),
            width:dims[uAxis]+2*thickness,height:dims[vAxis]+2*thickness};
  });
}
