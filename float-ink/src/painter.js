/* Reconstruct a bath from its recipe. The small preview cache also makes drag
   previews independent of pointer event frequency: a gesture always starts
   from the last committed surface. */
function makeFloatPainter(engine, baths) {
  let plate = '';
  let snapshots = new Map();
  function keep(key, pixels) {
    snapshots.delete(key);
    snapshots.set(key, pixels);
    if (snapshots.size > 5) {
      // The empty prefix is the original bath, retained for deep undo.
      for (const oldest of snapshots.keys()) {
        if (oldest !== '') { snapshots.delete(oldest); break; }
      }
    }
  }
  return function paint({ width, height, recipe, draft, cache = true }) {
    const identity = JSON.stringify([width, height, recipe.id, recipe.seed]);
    if (plate !== identity) {
      const base = baths.render(recipe.id, recipe.seed, width, height);
      snapshots = new Map([['', base]]);
      plate = identity;
    }
    let key = '';
    let pixels = snapshots.get('');
    let start = 0;
    const keys = recipe.ops.map((op, i) => {
      key += '|' + JSON.stringify(op);
      if (snapshots.has(key)) {
        pixels = snapshots.get(key);
        start = i + 1;
      }
      return key;
    });
    for (let i = start; i < recipe.ops.length; i++) {
      pixels = engine.apply(pixels, width, height, recipe.ops[i]);
      if (cache && ((i + 1) % 8 === 0 || i === recipe.ops.length - 1)) keep(keys[i], pixels);
    }
    if (draft) return engine.apply(pixels, width, height, draft);
    // The worker transfers ownership of the result. Its undo cache must keep
    // its own copy. An export uses a disposable, separate worker.
    return cache || recipe.ops.length === 0 ? pixels.slice() : pixels;
  };
}

function startFloatWorker() {
  const paint = makeFloatPainter(FloatEngine, FloatBaths);
  self.onmessage = ({ data }) => {
    try {
      const pixels = paint(data);
      self.postMessage({ pixels }, [pixels.buffer]);
    } catch (error) {
      self.postMessage({ error: String(error.message || error) });
    }
  };
}
