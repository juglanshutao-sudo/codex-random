(() => {
  'use strict';

  function unfoldedDistance(index, length, source, listener) {
    if (index === 0) return Math.abs(source - listener);

    // The path crosses two edge segments and any whole room tiles between them.
    // Summing their lengths preserves short paths and exact ties at the walls.
    const wholeTiles = (Math.abs(index) - 1) * length;
    const flipped = index % 2 !== 0;
    if (index < 0) {
      const sourceSegment = flipped ? source : length - source;
      return wholeTiles + (listener + sourceSegment);
    }
    const sourceSegment = flipped ? length - source : source;
    return wholeTiles + ((length - listener) + sourceSegment);
  }

  function wallContact(scene, ix, iy) {
    const { width, depth, source, listener } = scene;
    const vertical = ix !== 0;
    const axis = vertical ? 'x' : 'y';
    const along = vertical ? 'y' : 'x';
    const wallPosition = vertical ? (ix < 0 ? 0 : width) : (iy < 0 ? 0 : depth);
    const wall = vertical ? (ix < 0 ? 'left' : 'right') : (iy < 0 ? 'front' : 'back');

    const fromSource = Math.abs(source[axis] - wallPosition);
    const fromListener = Math.abs(listener[axis] - wallPosition);
    const span = fromSource + fromListener;
    // When both endpoints lie on this wall, their midpoint is a valid contact.
    const fraction = span === 0 ? 0.5 : fromSource / span;
    const bounce = {
      [axis]: wallPosition,
      [along]: source[along] + fraction * (listener[along] - source[along])
    };
    return { wall, bounce };
  }

  function compute(scene, order = 6) {
    const { width, depth, source, listener, reflection } = scene;
    const limit = Math.max(0, Math.min(6, Math.floor(order)));
    const paths = [];
    for (let ix = 0 - limit; ix <= limit; ix++) {
      const distanceX = unfoldedDistance(ix, width, source.x, listener.x);
      const yLimit = limit - Math.abs(ix);
      for (let iy = 0 - yLimit; iy <= yLimit; iy++) {
        const distanceY = unfoldedDistance(iy, depth, source.y, listener.y);
        const distance = Math.hypot(distanceX, distanceY);
        const pathOrder = Math.abs(ix) + Math.abs(iy);
        const contact = pathOrder === 1 ? wallContact(scene, ix, iy) : { wall: null, bounce: null };
        paths.push({
          ix, iy, order: pathOrder, distance, time: distance / 343,
          gain: reflection ** pathOrder / Math.max(1, distance),
          ...contact
        });
      }
    }
    return paths.sort((a, b) => a.time - b.time || a.order - b.order);
  }

  globalThis.RoomModel = { compute };
})();
