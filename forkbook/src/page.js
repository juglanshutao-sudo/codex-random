(function () {
  "use strict";

  function part(name, text) {
    const element = document.createElement("div");
    element.className = "folio__" + name;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function titleSize(title, isCover) {
    // Full-width glyphs take more space than most Latin letters at the same size.
    const ems = Array.from(title).reduce((width, character) => {
      if (character === " ") return width + 0.3;
      if (/[MW@%]/.test(character)) return width + 1;
      if (/[\x21-\x7e]/.test(character)) return width + 0.65;
      return width + 1;
    }, 0);
    const largest = isCover ? 18.8 : 11.9;
    const singleLineSize = 80 / Math.max(ems, 1);
    if (singleLineSize >= (isCover ? 11.7 : 8.8)) return Math.min(largest, singleLineSize);
    return Math.min(isCover ? 14 : 11.9, singleLineSize * 2);
  }

  function endingsOrChoices(choices) {
    const routes = part("routes");
    if (choices.length === 0) {
      routes.append(part("ending", "故事结局"));
      return routes;
    }
    for (const choice of choices) {
      const route = part("route");
      const target = "转 " + String(choice.to).padStart(2, "0") + " 页";
      route.append(part("choice", choice.label), part("target", target));
      routes.append(route);
    }
    return routes;
  }

  function render(page, index) {
    const root = document.createElement("div");
    const isCover = index === 0;
    const tone = ["paper", "sage", "rose"].includes(page.tone) ? page.tone : "paper";
    root.className = "folio folio--" + tone + (isCover ? " folio--cover" : " folio--inner");
    if (page.body.length > 50 || page.body.split("\n").length >= 4) root.classList.add("folio--dense");

    const layout = part("layout");
    const masthead = part("masthead");
    masthead.append(part("imprint", "FORKBOOK"), part("number", String(index + 1).padStart(2, "0") + " / 08"));

    const heading = part("title", page.title);
    heading.style.fontSize = titleSize(page.title, isCover) + "cqw";
    const art = part("art");
    art.setAttribute("aria-hidden", "true");
    art.innerHTML = globalThis.FoldArt.draw(page.art);
    const caption = part("caption");
    caption.append(part("body", page.body), endingsOrChoices(page.choices));
    if (isCover) {
      layout.append(masthead, heading, art, caption);
    } else {
      layout.append(masthead, art, heading, caption);
    }
    root.append(layout);
    return root;
  }

  globalThis.FoldPage = Object.freeze({ render });
})();
