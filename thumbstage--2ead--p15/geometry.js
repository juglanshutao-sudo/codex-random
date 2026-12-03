"use strict";
const heightAtGrip = [11, 30, 49];
function touchesGrip(points, y) {
  // Intersect the fore-edge outline at thumb height, in physical millimetres.
  const crossings = [];
  points.forEach(([x1, y1], i) => {
    const [x2, y2] = points[(i + 1) % points.length];
    if (y >= Math.min(y1, y2) && y < Math.max(y1, y2)) {
      crossings.push(x1 + (x2 - x1) * (y - y1) / (y2 - y1));
    }
  });
  return crossings.some(x => x > 90);
}

function nextOpening(stack, start, grip) {
  const keyIndex = stack.findIndex((leaf, i) =>
    i >= start && i + 1 < stack.length && touchesGrip(leaf.polygon, heightAtGrip[grip]));
  if (keyIndex < 0) return null;
  return { packet: stack.slice(start,keyIndex + 1), key: stack[keyIndex],
           exposed: stack[keyIndex + 1], next: keyIndex + 1 };
}
function readOpenings(stack,grip) {
  const openings = [];
  let start = 0, opening;
  while ((opening = nextOpening(stack,start,grip))) {
    openings.push(opening); start = opening.next;
  }
  return openings;
}
