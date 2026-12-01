(function (root) {
  "use strict";

  // Cover a pixel if its center falls within the round-ended segment.
  // This keeps sparse and dense samples of the same line equivalent.
  function paintSegment(mask, width, height, a, b, radius) {
    const left = Math.max(0, Math.ceil(Math.min(a.x, b.x) - radius - 0.5));
    const right = Math.min(width - 1, Math.floor(Math.max(a.x, b.x) + radius - 0.5));
    const top = Math.max(0, Math.ceil(Math.min(a.y, b.y) - radius - 0.5));
    const bottom = Math.min(height - 1, Math.floor(Math.max(a.y, b.y) + radius - 0.5));
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const lengthSquared = dx * dx + dy * dy;
    const radiusSquared = radius * radius;

    for (let y = top; y <= bottom; y++) {
      const py = y + 0.5 - a.y;
      for (let x = left; x <= right; x++) {
        const px = x + 0.5 - a.x;
        const projection = px * dx + py * dy;
        let covered;
        if (projection <= 0) {
          covered = px * px + py * py <= radiusSquared;
        } else if (projection >= lengthSquared) {
          const bx = x + 0.5 - b.x;
          const by = y + 0.5 - b.y;
          covered = bx * bx + by * by <= radiusSquared;
        } else {
          // Compare squared perpendicular distances without dividing. Pixel
          // centers exactly on a sloped brush boundary must also be covered.
          const cross = px * dy - py * dx;
          covered = cross * cross <= radiusSquared * lengthSquared;
        }
        if (covered) mask[y * width + x] = 1;
      }
    }
  }

  function rasterize(mask, width, height, stroke) {
    const {points, radius} = stroke;
    if (points.length === 1) paintSegment(mask, width, height, points[0], points[0], radius);
    for (let i = 1; i < points.length; i++) {
      paintSegment(mask, width, height, points[i - 1], points[i], radius);
    }
    return mask;
  }

  function attach(canvas, {isEnabled, getRadius, onCommit, onPreview}) {
    let pointerId = null;
    let stroke = null;
    let cursor = null;

    if (!canvas.hasAttribute("tabindex")) canvas.tabIndex = 0;

    function pointFromEvent(event, rect) {
      return {
        x: (event.clientX - rect.left) * canvas.width / rect.width,
        y: (event.clientY - rect.top) * canvas.height / rect.height
      };
    }

    function cursorAt(point) {
      if (point.x < 0 || point.y < 0 || point.x >= canvas.width || point.y >= canvas.height) return null;
      return {x: point.x, y: point.y, radius: stroke ? stroke.radius : getRadius()};
    }

    function append(point) {
      const last = stroke.points[stroke.points.length - 1];
      if (last.x !== point.x || last.y !== point.y) stroke.points.push(point);
    }

    function release() {
      const id = pointerId;
      pointerId = null;
      stroke = null;
      if (id !== null && canvas.hasPointerCapture(id)) canvas.releasePointerCapture(id);
    }

    function reset() {
      if (pointerId === null && !cursor) return;
      release();
      cursor = null;
      onPreview(null, null);
    }

    canvas.addEventListener("pointerdown", event => {
      if (!isEnabled() || pointerId !== null || event.button !== 0 || event.isPrimary === false) return;
      const rect = canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      event.preventDefault();
      canvas.focus({preventScroll: true});
      canvas.setPointerCapture(event.pointerId);
      pointerId = event.pointerId;
      const point = pointFromEvent(event, rect);
      stroke = {points: [point], radius: getRadius()};
      cursor = cursorAt(point);
      onPreview(stroke, cursor);
    });

    canvas.addEventListener("pointermove", event => {
      if (!isEnabled()) return reset();
      if ((pointerId !== null && pointerId !== event.pointerId) || event.isPrimary === false) return;
      if (!stroke && event.pointerType === "touch") return;
      const rect = canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      const point = pointFromEvent(event, rect);
      if (stroke) {
        const samples = event.getCoalescedEvents ? event.getCoalescedEvents() : [];
        for (const sample of samples) append(pointFromEvent(sample, rect));
        append(point);
      }
      cursor = cursorAt(point);
      onPreview(stroke, cursor);
    });

    canvas.addEventListener("pointerup", event => {
      if (pointerId !== event.pointerId) return;
      const rect = canvas.getBoundingClientRect();
      if (!isEnabled() || !rect.width || !rect.height) return reset();
      const point = pointFromEvent(event, rect);
      append(point);
      const completed = stroke;
      release();
      cursor = event.pointerType === "touch" ? null : cursorAt(point);
      onPreview(null, cursor);
      onCommit(completed);
    });

    function cancelPointer(event) {
      if (pointerId === event.pointerId) reset();
    }
    canvas.addEventListener("pointercancel", cancelPointer);
    canvas.addEventListener("lostpointercapture", cancelPointer);
    canvas.addEventListener("pointerleave", () => {
      if (!stroke && cursor) reset();
    });
    canvas.addEventListener("blur", reset);

    function startCursor() {
      return {x: Math.floor(canvas.width / 2) + 0.5, y: Math.floor(canvas.height / 2) + 0.5, radius: getRadius()};
    }

    canvas.addEventListener("focus", () => {
      if (isEnabled() && !cursor) {
        cursor = startCursor();
        onPreview(null, cursor);
      }
    });

    const arrows = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]};
    canvas.addEventListener("keydown", event => {
      if (!isEnabled() || stroke || event.altKey || event.ctrlKey || event.metaKey) return;
      const direction = Object.hasOwn(arrows, event.key) && arrows[event.key];
      const space = event.key === " " || event.code === "Space";
      if (!direction && !space) return;
      event.preventDefault();
      if (!cursor) cursor = startCursor();
      const radius = getRadius();
      if (direction) {
        const step = event.shiftKey ? 10 : 1;
        cursor = {
          x: Math.max(0.5, Math.min(canvas.width - 0.5, cursor.x + step * direction[0])),
          y: Math.max(0.5, Math.min(canvas.height - 0.5, cursor.y + step * direction[1])),
          radius
        };
      } else {
        cursor = {x: cursor.x, y: cursor.y, radius};
      }
      onPreview(null, cursor);
      if (space && !event.repeat) onCommit({points: [{x: cursor.x, y: cursor.y}], radius});
    });

    return {reset};
  }

  const api = {attach, rasterize};
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Brush = api;
})(typeof globalThis === "object" ? globalThis : self);
