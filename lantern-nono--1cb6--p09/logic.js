const InkLogic = (() => {
  const cache = new Map();
  function runs(line) {
    const result = [];
    let last = 0;
    for (const cell of line) {
      if (cell > 0) {
        if (cell === last) result[result.length - 1][1]++;
        else result.push([cell, 1]);
      }
      last = cell;
    }
    return result;
  }
  function patterns(size, clues) {
    const key = JSON.stringify([size, clues]);
    if (cache.has(key)) return cache.get(key);
    const result = [];
    const row = Array(size).fill(0);
    function place(i, start) {
      if (i === clues.length) { result.push(row.slice()); return; }
      const [ink, length] = clues[i];
      for (let x = start; x + length <= size; x++) {
        row.fill(ink, x, x + length);
        place(i + 1, x + length + (clues[i + 1]?.[0] === ink ? 1 : 0));
        row.fill(0, x, x + length);
      }
    }
    place(0, 0);
    cache.set(key, result);
    return result;
  }
  function layout(rows) {
    const image = rows.map(r => Array.from(r, Number));
    const size = image.length;
    const flattened = image.flat();
    const indices = Array.from({length:size}, (_, i) => i);
    const lines = [false, true].flatMap(vertical => indices.map(k => {
      const ids = indices.map(i => vertical ? i * size + k : k * size + i);
      const clues = runs(ids.map(id => flattened[id]));
      return {ids, clues, vertical, k, options:patterns(size, clues)};
    }));
    return {size, lines};
  }
  function inspect(line, board) {
    return line.options.filter(option => line.ids.every((id, i) => board[id] < 0 || board[id] === option[i]));
  }
  function explain(lines, board) {
    const suggestions = [];
    for (const line of lines) {
      const options = inspect(line, board);
      if (!options.length) return {kind:"conflict", line};
      line.ids.forEach((id, pos) => {
        if (board[id] < 0 && options.every(o => o[pos] === options[0][pos]))
          suggestions.push({kind:"forced", line, id, value:options[0][pos], options});
      });
    }
    // A distant contradiction can coexist with locally valid rows and columns.
    const projected = board.slice();
    let changed;
    do {
      changed = false;
      for (const line of lines) {
        const options = inspect(line, projected);
        if (!options.length) return {kind:"chain", line};
        line.ids.forEach((id, pos) => {
          if (projected[id] < 0 && options.every(o => o[pos] === options[0][pos])) {
            projected[id] = options[0][pos]; changed = true;
          }
        });
      }
    } while (changed);
    suggestions.sort((a,b) => Number(a.value === 0) - Number(b.value === 0) || a.options.length - b.options.length);
    return suggestions[0] || {kind:"none"};
  }
  function complete(lines, board) {
    return lines.every(line => JSON.stringify(runs(line.ids.map(id => board[id]))) === JSON.stringify(line.clues));
  }
  return {runs, patterns, layout, inspect, explain, complete};
})();
if (typeof module !== "undefined") module.exports = InkLogic;
