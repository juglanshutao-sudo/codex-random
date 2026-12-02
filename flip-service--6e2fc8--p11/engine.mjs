const tables = new Map();
export const stages = [
  ["开档试盘", "20:00", 4, 3, 2],
  ["窗边双人桌", "20:45", 4, 4, 1],
  ["晚场散客", "21:30", 4, 6, 1],
  ["雨夜加座", "22:15", 5, 6, 1],
  ["散场高峰", "23:00", 5, 8, 1],
  ["末班车包桌", "23:45", 6, 8, 1],
  ["打烊前一桌", "00:30", 6, 9, 0]
];
export function validate(stack) {
  if (!Array.isArray(stack) || stack.length < 3 || stack.length > 6 ||
      stack.some(v => !Number.isInteger(v) || !v || Math.abs(v) > stack.length) ||
      new Set(stack.map(Math.abs)).size !== stack.length) throw new Error("Invalid signed plate stack");
}
export function flip(stack, depth) {
  if (!Number.isInteger(depth) || depth < 1 || depth > stack.length) throw new Error("Invalid flip depth");
  return stack.slice(0, depth).reverse().map(v => -v).concat(stack.slice(depth));
}
function pack(stack) {
  return stack.reduceRight((key, v) => (key << 4) | Math.abs(v) | (v < 0 ? 8 : 0), 0);
}
function unpack(key) {
  const result = [];
  while (key) {
    result.push((key & 7) * ((key & 8) ? -1 : 1));
    key >>>= 4;
  }
  return result;
}
// Each plate uses a nibble, with the top plate in the low nibble.
function neighbors(key, count) {
  const result = [];
  let prefix = 0;
  let tail = key;
  for (let depth = 1; depth <= count; depth++) {
    prefix = (prefix << 4) | ((tail & 15) ^ 8);
    tail >>>= 4;
    result.push((tail << (4 * depth)) | prefix);
  }
  return result;
}
function table(n) {
  if (tables.has(n)) return tables.get(n);
  const goal = pack(Array.from({length:n}, (_, i) => i + 1));
  const states = [goal], distance = new Map([[goal,0]]), layers = [[goal]];
  for (let i = 0; i < states.length; i++) {
    const key = states[i], d = distance.get(key) + 1;
    for (const child of neighbors(key, n)) {
      if (distance.has(child)) continue;
      states.push(child);
      distance.set(child, d);
      (layers[d] ??= []).push(child);
    }
  }
  const built = {distance, layers};
  tables.set(n, built);
  return built;
}
export function shortest(stack) {
  validate(stack);
  const {distance} = table(stack.length);
  let key = pack(stack);
  const steps = [];
  for (let d = distance.get(key); d > 0; d--) {
    const next = neighbors(key, stack.length);
    const i = next.findIndex(child => distance.get(child) === d - 1);
    steps.push(i + 1);
    key = next[i];
  }
  return steps;
}
export function distance(stack) {
  validate(stack);
  return table(stack.length).distance.get(pack(stack));
}
export function ticket(number) {
  if (!Number.isSafeInteger(number) || number < 1 || number > 999999) throw new Error("Invalid ticket number");
  const campaign = number <= stages.length;
  const [name, time, size, par, slack] = campaign ? stages[number - 1] :
    ["深夜加单", "01:00+", 5 + (number % 2), 5 + (number % 5), number % 3 === 0 ? 0 : 1];
  const pool = table(size).layers[par];
  let hash = Math.imul(number ^ 0x26d, 0x45d9f3b);
  hash = Math.imul(hash ^ (hash >>> 16), 0x45d9f3b);
  const initial = number === 1 ? [-2,3,-1,4] : unpack(pool[((hash ^ (hash >>> 16)) >>> 0) % pool.length]);
  return {number, name, time, size, par, limit:par + slack, initial};
}
export function status(order, moves) {
  const stack = moves.reduce(flip, order.initial);
  return {stack, result:stack.every((v,i) => v === i + 1) ? "served" : moves.length >= order.limit ? "late" : "open"};
}
// Exactly the graph neighbors in the next lower distance layer.
export function bestChoices(stack) {
  validate(stack);
  const {distance: dist} = table(stack.length);
  const key = pack(stack), target = dist.get(key) - 1;
  return neighbors(key, stack.length).flatMap((child,i) => dist.get(child) === target ? [i+1] : []);
}

export function analyzeLine(initial, moves) {
  let stack = initial;
  return moves.map((depth, i) => {
    const before = distance(stack);
    const options = bestChoices(stack);
    stack = flip(stack, depth);
    const after = distance(stack);
    // Potential change plus the move cost. The sum telescopes along the line.
    return {depth, before, after, extra: 1 + after - before, optimalDepths: options,
      immediateInverse: i > 0 && moves[i-1] === depth};
  });
}

export function certificate(order, moves) {
  const optimal = shortest(order.initial);
  const {stack, result} = status(order, moves);
  return {format:"flip-service/1", ticket:order.number, initial:order.initial, budget:order.limit, moves:[...moves],
    final:stack, result, shortest:optimal, minimum:optimal.length, strategy:analyzeLine(order.initial, moves)};
}
