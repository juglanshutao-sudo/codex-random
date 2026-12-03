'use strict';
const TurnGeometry = (() => {
  const cols = 7, rows = 9, tracking = 2;
  function opposite(count, slot, x, y) {
    return [count - 1 - slot, cols - 1 - x, rows - 1 - y];
  }
  function locate(count, turned, slot, x, y) {
    return turned ? opposite(count, slot, x, y) : [slot, x, y];
  }
  function width(count) {
    return count * cols + (count - 1) * tracking;
  }
  return {cols, rows, tracking, opposite, locate, width};
})();
if (typeof module !== 'undefined') module.exports = TurnGeometry;
