// A state pair holds exactly two binary strings, ordered earlier to later.
export function update(other, middle, rule) {
  const width = middle.length;
  let row = '';
  for (let x = 0; x < width; x++) {
    const code = (Number(middle[(x + width - 1) % width]) << 2) |
      (Number(middle[x]) << 1) | Number(middle[(x + 1) % width]);
    row += Number(other[x]) ^ ((rule >> code) & 1);
  }
  return row;
}
export function advance([a,b], rule) { return [b, update(a,b,rule)]; }
export function rewind([a,b], rule) { return [update(b,a,rule), a]; }
export function travel(pair, rule, distance) {
  const step = distance < 0 ? rewind : advance;
  for (let i = 0; i < Math.abs(distance); i++) pair = step(pair,rule);
  return pair;
}
export function flip(row, x) { return row.slice(0,x) + (row[x] === '1' ? '0' : '1') + row.slice(x+1); }
export function sequence(plate, start, count) {
  let pair = travel(plate.pair, plate.rule, start - plate.anchor);
  const rows = [];
  for (let i=0; i<count; i++) {
    rows.push(pair[1]);
    pair = advance(pair,plate.rule);
  }
  return rows;
}
