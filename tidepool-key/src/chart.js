(function () {
  "use strict";

  const colors = Object.freeze({ ink: "#163e42", accent: "#c65330", paper: "#f4edda" });
  const muted = "#556b65";
  const hairline = "#9aaba0";
  const serif = "'Noto Serif CJK SC','Songti SC','Source Han Serif SC',SimSun,Georgia,serif";
  const sans = "'Noto Sans CJK SC','PingFang SC','Microsoft YaHei',Arial,sans-serif";
  const roman = "Georgia,'Times New Roman',serif";
  const mono = "'Courier New',monospace";

  function esc(value) {
    return String(value).replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&apos;");
  }

  function text(x, y, content, size, attrs = "") {
    return `<text x="${x}" y="${y}" font-size="${size}" ${attrs}>${esc(content)}</text>`;
  }

  function line(d, color = hairline, width = 0.25, attrs = "") {
    return `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" ${attrs}/>`;
  }

  function rectangle(x, y, w, h, fill, attrs = "") {
    return `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" ${attrs}/>`;
  }

  function number(n) {
    return String(n).padStart(2, "0");
  }

  // All questions in the reference dataset are Chinese. Keep punctuation
  // attached to its preceding ideograph and balance multi-line labels.
  function wrapQuestion(question, maxCharacters) {
    const chars = Array.from(question);
    const rows = Math.ceil(chars.length / maxCharacters);
    const lines = [];
    let start = 0;
    for (let left = rows; left > 0; left--) {
      let end = start + Math.ceil((chars.length - start) / left);
      if (left > 1 && /^[，、。？；：！]$/u.test(chars[end]) && end - start < maxCharacters) end++;
      else if (left > 1 && /^[，、。？；：！]$/u.test(chars[end]) && end - start > 1) end--;
      lines.push(chars.slice(start, end).join(""));
      start = end;
    }
    return lines;
  }

  function diagram(root, species, traits) {
    const decisions = [], results = [], branches = [];
    let maxDepth = 0;

    function visit(node, depth) {
      const mark = { node, depth, x: 0, y: 0 };
      if (node.trait === null) {
        mark.order = results.length;
        results.push(mark);
        maxDepth = Math.max(maxDepth, depth);
      } else {
        mark.index = decisions.length + 1;
        decisions.push(mark);
        mark.yes = visit(node.yes, depth + 1);
        mark.no = visit(node.no, depth + 1);
        branches.push([mark, mark.yes, true], [mark, mark.no, false]);
      }
      return mark;
    }
    const first = visit(root, 0);
    if (!decisions.length) return singleResult(first, species);

    const start = 10, terminal = 239;
    const step = (terminal - start) / maxDepth;
    const nodeWidth = Math.min(58, step - 13.5);
    const top = 36, area = 105;
    // Depth sets the column. An ancestor sits between its children while the
    // ordered leaves occupy separate lanes, so orthogonal branches never cross.
    for (const leaf of results) {
      leaf.x = terminal;
      leaf.y = top + (leaf.order + 0.5) * area / results.length;
    }
    for (let i = decisions.length - 1; i >= 0; i--) {
      const mark = decisions[i];
      mark.x = start + mark.depth * step;
      mark.y = (mark.yes.y + mark.no.y) / 2;
    }

    const paths = branches.map(([from, to, yes]) => {
      const begin = from.x + nodeWidth;
      const knee = begin + Math.min(6, (to.x - begin) / 3);
      const stroke = yes ? colors.ink : colors.accent;
      const dash = yes ? "" : 'stroke-dasharray="1.4 0.9"';
      return line(`M${begin} ${from.y}H${knee}V${to.y}H${to.x}`, stroke, 0.48, dash) +
        rectangle(to.x - 6.4, to.y - 2.8, 4.8, 5.6, colors.paper) +
        text(to.x - 4, to.y + 1.12, yes ? "是" : "否", 3, `text-anchor="middle" fill="${stroke}" font-weight="700"`);
    }).join("");

    const nodes = decisions.map(mark => {
      const isRoot = mark === first;
      const font = 3.5;
      const lines = wrapQuestion(traits.get(mark.node.trait).question, Math.floor((nodeWidth - 6) / font));
      const h = 10 + lines.length * 4.65;
      const y = mark.y - h / 2;
      const fg = isRoot ? colors.paper : colors.ink;
      const bg = isRoot ? colors.ink : "#e8e6d3";
      const label = isRoot ? "起点" : "检索";
      return `<g data-trait="${esc(mark.node.trait)}" fill="${fg}">` +
        rectangle(mark.x, y, nodeWidth, h, bg, `stroke="${colors.ink}" stroke-width="0.32"`) +
        text(mark.x + 3, y + 4.75, label, 2.7, 'font-weight="700"') +
        text(mark.x + nodeWidth - 3, y + 4.8, number(mark.index), 2.85, `font-family="${mono}" text-anchor="end"`) +
        line(`M${mark.x + 3} ${y + 6.3}h${nodeWidth - 6}`, isRoot ? "#8da9a2" : hairline, 0.22) +
        lines.map((s, i) => text(mark.x + 3, y + 11.3 + i * 4.65, s, font)).join("") +
        "</g>";
    }).join("");

    return paths + nodes + results.map(mark => {
      const members = mark.node.ids.map(id => species.get(id));
      const h = members.length === 1 ? 11 : 8 + Math.ceil(members.length / 2) * 5.2;
      const y = mark.y - h / 2;
      let label;
      if (members.length === 1) {
        const item = members[0];
        label = text(mark.x + 3, y + 7.25, item.plate, 3.5, `font-family="${mono}" fill="${colors.accent}" font-weight="700"`) +
          text(mark.x + 12, y + 7.6, item.name, 4.45, `font-family="${serif}" font-weight="700"`);
      } else {
        label = text(mark.x + 3, y + 4.7, `仍有 ${members.length} 个候选`, 2.85, `fill="${muted}"`) +
          members.map((item, i) => text(mark.x + 3 + (i % 2) * 23.5, y + 10.1 + Math.floor(i / 2) * 5.2,
            `${item.plate}  ${item.name}`, 3.4)).join("");
      }
      return `<g data-result="${esc(mark.node.ids.join(" "))}">` +
        rectangle(mark.x, y, 48, h, "#eee7d2", `stroke="${hairline}" stroke-width="0.26"`) +
        rectangle(mark.x, y, 0.9, h, members.length === 1 ? colors.ink : colors.accent) + label + "</g>";
    }).join("");
  }

  function singleResult(mark, species) {
    const members = mark.node.ids.map(id => species.get(id));
    const many = members.length > 1;
    const ids = esc(mark.node.ids.join(" "));
    const description = many ? "当前特征还无法分开这些图版。" : "这一组对应一幅图版。";
    return rectangle(10, 69, 79, 34, colors.ink) +
      text(15, 78, "起点", 3.2, `fill="${colors.paper}" font-weight="700"`) +
      line("M15 81H84", "#8da9a2", 0.25) +
      text(15, 91.5, description, 3.9, `fill="${colors.paper}"`) +
      line("M89 86H126", colors.ink, 0.55) +
      `<g data-result="${ids}">` + rectangle(126, 59, 147, 54, "#e8e6d3", `stroke="${hairline}" stroke-width="0.3"`) +
      text(132, 70, many ? `仍有 ${members.length} 个候选` : "图版", 4.6, `font-family="${serif}" font-weight="700"`) +
      line("M132 74H267") +
      members.map((item, i) => {
        const x = 133 + i % 3 * 45, y = 86 + Math.floor(i / 3) * 14;
        return text(x, y, item.plate, 3.7, `fill="${colors.accent}" font-family="${mono}"`) +
          text(x + 9, y, item.name, 4.7, `font-family="${serif}" font-weight="700"`);
      }).join("") + "</g>";
  }

  function atlas(species) {
    const tile = 277 / species.length;
    return line("M10 145H287", colors.ink, 0.48) +
      text(10, 152.3, "图版索引", 4.1, `font-family="${serif}" font-weight="700"`) +
      text(287, 151.9, "REFERENCE PLATES", 2.7, `font-family="${mono}" text-anchor="end" letter-spacing="0.5" fill="${muted}"`) +
      species.map((item, i) => {
        const x = 10 + i * tile;
        const center = x + tile / 2;
        const art = globalThis.TideArt.draw(item.id, colors);
        return `<g data-specimen="${esc(item.id)}">` +
          (i ? line(`M${x} 155.8v38`, hairline, 0.22) : "") +
          `<svg x="${x + 2.4}" y="156" width="${tile - 4.8}" height="25.3" viewBox="0 0 160 100" aria-hidden="true">${art}</svg>` +
          text(center, 187.1, `${item.plate}  ${item.name}`, 4.4, `text-anchor="middle" font-family="${serif}" font-weight="700"`) +
          text(center, 192.7, item.english, 3.5, `text-anchor="middle" font-family="${roman}" font-style="italic" fill="${muted}"`) + "</g>";
      }).join("");
  }

  function svg(tree) {
    const { species, traits } = globalThis.TideKey;
    const indexed = species.map((item, index) => ({ ...item, plate: number(index + 1) }));
    const chart = diagram(tree, new Map(indexed.map(s => [s.id, s])), new Map(traits.map(t => [t.id, t])));
    const guide = tree.trait === null ? "从起点查看候选，按编号核对下方图版。" :
      "沿实线「是 YES」或虚线「否 NO」前进，按编号核对图版。";
    return `<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210" role="img" aria-label="潮池二歧检索表" xml:lang="zh-CN">` +
      `<title>潮池二歧检索表</title><desc>${guide}</desc>` +
      rectangle(0, 0, 297, 210, colors.paper) +
      `<g fill="${colors.ink}" font-family="${sans}">` +
      text(10, 10, "TIDEPOOL FIELD STUDIES", 2.7, `font-family="${mono}" letter-spacing="0.62" fill="${muted}"`) +
      text(10, 23.8, "潮池二歧检索表", 9.1, `font-family="${serif}" font-weight="700"`) +
      text(287, 12.6, "仅适用于本册六幅图版", 3.9, 'text-anchor="end" font-weight="700"') +
      text(287, 21.9, guide, 3.3, `text-anchor="end" fill="${muted}"`) +
      line("M10 29H287", colors.ink, 0.7) + line("M10 30.6H287", colors.ink, 0.2) +
      chart + atlas(indexed) + line("M10 198H287", colors.ink, 0.5) +
      text(10, 204.2, "潮间检索簿", 2.9, `font-family="${serif}" font-weight="700"`) +
      text(28.5, 204.2, "INTERTIDAL KEY", 2.6, `font-family="${roman}" font-style="italic" letter-spacing="0.38"`) +
      text(287, 204.2, "PLATE  I", 2.6, `font-family="${mono}" text-anchor="end" letter-spacing="0.45"`) +
      "</g></svg>";
  }

  globalThis.TideChart = Object.freeze({ svg });
})();
