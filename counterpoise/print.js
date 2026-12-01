(function () {
  "use strict";

  const ns = "http://www.w3.org/2000/svg";
  const ink = "#253330";
  const quiet = "#505e56";
  const red = "#b73c2a";
  const serif = 'Georgia, "Noto Serif CJK SC", "Songti SC", SimSun, serif';
  const mono = '"Courier New", "Noto Sans Mono CJK SC", monospace';
  const sans = '"Helvetica Neue", Arial, "Noto Sans CJK SC", "PingFang SC", sans-serif';

  function element(parent, tag, attributes = {}, value) {
    const node = parent.ownerDocument.createElementNS(ns, tag);
    for (const [key, attribute] of Object.entries(attributes)) {
      node.setAttribute(key, attribute);
    }
    if (value !== undefined) node.textContent = value;
    parent.appendChild(node);
    return node;
  }

  function svg(study, state, measured) {
    const doc = document.implementation.createDocument(ns, "svg", null);
    const sheet = doc.documentElement;
    sheet.setAttribute("width", "760");
    sheet.setAttribute("height", "950");
    sheet.setAttribute("viewBox", "0 0 760 950");
    sheet.setAttribute("role", "img");
    sheet.setAttribute("aria-labelledby", "print-title print-description");
    sheet.setAttribute("lang", "zh-CN");
    const number = String(globalThis.MobileStudies.findIndex(item => item.id === study.id) + 1)
      .padStart(2, "0");
    const status = `已平衡 ${measured.balanced} / ${measured.total}`;
    element(sheet, "title", { id: "print-title" }, `${study.title} · ${study.en}`);
    element(sheet, "desc", { id: "print-description" },
      `悬挂雕塑第 ${number} 号图版。当前姿态与各杆的悬点、倾角和质量记录。${status}。`);
    element(sheet, "rect", { width: 760, height: 950, fill: "#f7f2e6" });

    function text(x, y, value, size, font, options = {}) {
      return element(sheet, "text", {
        x, y, "font-size": size, "font-family": font, fill: ink, ...options
      }, value);
    }

    function rule(y, color) {
      element(sheet, "line", { x1: 44, y1: y, x2: 716, y2: y, stroke: color });
    }

    text(44, 44, "COUNTERPOISE", 13, mono, { "letter-spacing": 2.5 });
    text(716, 44, "MOBILE STUDIES", 13, mono, {
      "text-anchor": "end", "letter-spacing": 2, fill: quiet
    });
    rule(59, ink);
    text(44, 146, study.title, 73, serif);
    text(48, 187, study.en, 31, serif, { "font-style": "italic" });
    text(716, 143, number, 76, serif, { "text-anchor": "end", fill: red });
    text(714, 168, "PLATE", 12, mono, {
      "text-anchor": "end", "letter-spacing": 2, fill: red
    });

    // Anchor the register to the foot of the sheet so simpler mobiles have more space.
    const registerY = 819 - study.arms.length * 30;
    const drawing = element(sheet, "svg", {
      x: 34, y: 211, width: 692, height: registerY - 231, "aria-hidden": "true"
    });
    globalThis.MobileDrawing.render(drawing, study, state, measured, {
      selectedArm: null, selectedSlot: null, swapMode: false, guides: false, clean: true
    });

    rule(registerY, ink);
    text(44, registerY + 35, "悬挂记录", 22, serif);
    text(716, registerY + 33, status, 14, sans, { "text-anchor": "end", fill: quiet });
    const column = [44, 394, 534, 716];
    ["悬杆", "悬点", "倾角", "支承总质量"].forEach((label, index) => {
      text(column[index], registerY + 68, label, 13, sans, {
        fill: quiet, "text-anchor": index === 0 ? "start" : "end"
      });
    });
    rule(registerY + 79, "#c4c2ae");
    study.arms.forEach((arm, index) => {
      const reading = measured.arms[arm.id];
      const y = registerY + 103 + 30 * index;
      const angle = Number(reading.angle.toFixed(2));
      const sign = angle < 0 ? "−" : angle > 0 ? "+" : "";
      text(column[0], y, arm.name, 17, serif);
      const values = [
        `${state.pivots[arm.id].toFixed(1)}%`,
        `${sign}${Math.abs(angle).toFixed(2)}°`,
        String(reading.mass)
      ];
      values.forEach((value, i) => {
        text(column[i + 1], y, value, 16, mono, { "text-anchor": "end" });
      });
    });
    rule(901, ink);
    text(44, 925, "悬点从杆的左端起算，右端下倾时角度为正。", 12, sans, { fill: quiet });
    text(716, 925, "质量单位 g", 12, sans, { fill: quiet, "text-anchor": "end" });

    return '<?xml version="1.0" encoding="UTF-8"?>\n' + new XMLSerializer().serializeToString(doc);
  }

  globalThis.MobilePrint = { svg };
})();
