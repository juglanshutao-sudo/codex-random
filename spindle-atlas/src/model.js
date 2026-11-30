(() => {
  'use strict';

  const cellCount = 12;

  function wrap(index) {
    return ((index % cellCount) + cellCount) % cellCount;
  }

  function sequence(stride) {
    return Array.from({ length: cellCount }, (_, index) => wrap(index * stride));
  }

  function positionAfter(startPosition, elapsedMs, rpm) {
    return startPosition + elapsedMs * rpm * cellCount / 60000;
  }

  // Integer positions put the middle of a printed sector at the top.
  // The slit between two adjacent sectors crosses at the half-integer.
  function cellAt(position) {
    return wrap(Math.floor(position + 0.5));
  }

  function replacePose(sequence, cell, pose) {
    const updated = sequence.slice();
    updated[wrap(cell)] = wrap(pose);
    return updated;
  }

  const model = { wrap, sequence, positionAfter, cellAt, replacePose };
  globalThis.SA_Model = model;
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = model;
  }
})();
