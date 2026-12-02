// Embedded in each standalone plate. The compiler resolves these viewBox coordinates.
(() => {
  const plate = document.documentElement;
  const picker = document.getElementById("picker");
  const cursor = document.getElementById("pick-cursor");
  const readout = document.getElementById("pick-readout");
  let x = 400;
  let y = 373;

  function showPoint(newX, newY) {
    x = Math.max(0, Math.min(800, newX));
    y = Math.max(0, Math.min(700, newY));
    cursor.setAttribute("transform", "translate(" + x + " " + y + ")");
    cursor.setAttribute("visibility", "visible");
    readout.textContent = "--at " + x.toFixed(3) + " " + y.toFixed(3);
  }

  plate.setAttribute("data-picker-ready", "");
  picker.setAttribute("visibility", "visible");
  plate.setAttribute("tabindex", "0");
  plate.addEventListener("click", event => {
    const matrix = plate.getScreenCTM();
    if (!matrix) return;
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    showPoint(point.x, point.y);
  });
  const arrows = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
  plate.addEventListener("keydown", event => {
    const direction = arrows[event.key];
    if (!direction) return;
    event.preventDefault();
    const step = event.shiftKey ? 10 : 1;
    showPoint(x + direction[0] * step, y + direction[1] * step);
  });
})();
