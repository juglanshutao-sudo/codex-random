(() => {
  "use strict";

  const pages = [
    {
      title: "选股道，定辆数",
      body: "本例要把 01、02 两辆车依次编入 01 道。先选停有这两辆车的 02 道，把调动车数设为 2。",
      track: "02",
      description: "牵出线和 01 道均空。02 道从道岔向内依次停着 01、02 号车。"
    },
    {
      title: "牵出到道岔另一侧",
      body: "按「牵出」，靠近道岔的 01 号先过岔，02 号紧随其后。两辆车停稳时，02 号离道岔最近。",
      track: "head",
      description: "两条股道均空。牵出线在道岔左侧，从道岔向外依次是 02、01 号车。"
    },
    {
      title: "换股道，推入就位",
      body: "改选空的 01 道，保持 2 辆，按「推入」。02 号先入道、停在深处，01 号停在道口。",
      track: "01",
      description: "牵出线和 02 道均空。01 道从道岔向内依次是 01、02 号车，符合本例工单。"
    }
  ];

  const css = `
    #manual {
      --manual-paper: #f5f0e2;
      --manual-ink: #1e302e;
      --manual-red: #ac3c26;
      --manual-rule: #bdb7a7;
      box-sizing: border-box; position: fixed; inset: 0; margin: auto;
      width: min(35rem, calc(100% - 2rem)); max-width: none;
      max-height: calc(100vh - 2rem); max-height: calc(100dvh - 2rem);
      padding: 0; overflow: auto; overscroll-behavior: contain;
      color: var(--manual-ink); background: var(--manual-paper);
      border: 1px solid var(--manual-ink); border-top: 5px solid var(--manual-red);
      border-radius: 2px; box-shadow: 0 14px 60px #16252260;
      text-align: left; letter-spacing: normal;
      font: 400 15px/1.6 "Noto Sans CJK SC","Microsoft YaHei",sans-serif;
    }
    #manual::backdrop { background: rgba(16, 26, 24, .7); }
    #manual .yg-sheet { padding: clamp(17px, 4vw, 30px); }
    #manual .yg-header, #manual .yg-controls, #manual .yg-page-nav,
    #manual .yg-stage-heading { display: flex; align-items: center; }
    #manual .yg-header { gap: 16px; justify-content: space-between; margin-bottom: 18px; }
    #manual h2, #manual h3, #manual p { margin: 0; padding: 0; color: var(--manual-ink); }
    #manual h2 { font: 700 clamp(25px, 5vw, 32px)/1.2 "Noto Serif CJK SC","Songti SC",serif; }
    #manual h3 { font: 700 20px/1.4 "Noto Serif CJK SC","Songti SC",serif; }
    #manual button { appearance: none; position: static; display: inline-flex;
      align-items: center; justify-content: center; gap: 7px; width: auto; height: auto;
      min-height: 44px; box-sizing: border-box; padding: 8px 13px; border-radius: 2px;
      border: 1px solid var(--manual-ink); background: transparent; box-shadow: none;
      color: var(--manual-ink); font-family: inherit;
      font-size: 14px; font-weight: 650; line-height: 1.3; cursor: pointer;
    }
    #manual button:focus-visible { outline: 3px solid var(--manual-red); outline-offset: 3px; }
    #manual button.yg-close { flex: 0 0 44px; width: 44px; padding: 0; }
    #manual button.yg-next { color: var(--manual-paper); background: var(--manual-ink); }
    #manual button:disabled { color: #716e62; border-color: #bcb6a7; cursor: default; }
    #manual button:not(:disabled):hover { color: var(--manual-paper); background: var(--manual-red); }
    #manual button svg { display: block; width: 16px; height: 16px; margin: 0; }
    #manual .yg-reference { display: grid; grid-template-columns: max-content 1fr;
      gap: 4px 12px; margin: 0 0 21px; padding: 11px 0; border-block: 1px solid var(--manual-rule);
      font-size: 13px; line-height: 1.65; }
    #manual .yg-reference dt { margin: 0; font-weight: 750; color: var(--manual-red); }
    #manual .yg-reference dd { margin: 0; }
    #manual .yg-stage-heading { gap: 10px; margin-bottom: 7px; }
    #manual .yg-copy { min-height: 3.2em; font-size: 15px; line-height: 1.6; }
    #manual .yg-board { margin: 14px 0 18px; padding: 3px 5px 0; border: 1px solid var(--manual-rule);
      background-color: #eae6d8;
      background-image: radial-gradient(#888a762e .8px, transparent .8px); background-size: 8px 8px; }
    #manual .yg-diagram { display: block; width: 100%; height: auto; }
    #manual .yg-track { fill: none; stroke: #59605a; stroke-width: 2.2; }
    #manual .yg-track-text { fill: var(--manual-ink); font-family: inherit; font-size: 16px; font-weight: 650; }
    #manual .yg-junction { fill: var(--manual-red); font-family: inherit; font-size: 13px; }
    #manual .yg-car text { fill: #fff7e8; font: 700 16px/1 ui-monospace,monospace; }
    #manual .yg-controls { justify-content: space-between; gap: 8px; }
    #manual .yg-page-nav { gap: 8px; }
    #manual .yg-pages { color: #53574b; font: 600 13px/1.4 ui-monospace,monospace; }
    @media (max-width: 420px) {
      #manual .yg-track-text, #manual .yg-car text { font-size: 20px; }
      #manual .yg-junction { font-size: 17px; }
    }
    @media (max-width: 380px) {
      #manual { width: calc(100% - 1rem); }
      #manual .yg-sheet { padding: 15px; }
      #manual .yg-reference { gap: 5px 6px; }
      #manual button { padding: 8px 10px; }
    }
  `;

  function icon(path) {
    return `<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7"
      stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
  }

  function wagon(number, color) {
    return `<g class="yg-car" data-car="${number}">
      <path d="M2 -5H43" stroke="#283630" stroke-width="2"/>
      <circle cx="10" cy="-4" r="3.5" fill="#283630"/><circle cx="35" cy="-4" r="3.5" fill="#283630"/>
      <rect x="1" y="-29" width="43" height="22" rx="2" fill="${color}" stroke="#283630" stroke-width="1.4"/>
      <text x="22.5" y="-12.5" text-anchor="middle">${number}</text>
    </g>`;
  }

  function init() {
    const dialog = document.getElementById("manual");
    const opener = document.getElementById("manual-open");
    if (!dialog || !opener) return;
    let step = 0;
    let returnFocus = opener;
    let startedOnBackdrop = false;

    dialog.setAttribute("aria-labelledby", "yg-title");
    opener.setAttribute("aria-haspopup", "dialog");
    opener.setAttribute("aria-controls", dialog.id);
    dialog.innerHTML = `
      <style>${css}</style>
      <div class="yg-sheet">
        <header class="yg-header">
          <h2 id="yg-title" tabindex="-1">行车手册</h2>
          <button class="yg-close" type="button" aria-label="关闭行车手册">${icon("M4 4l12 12M16 4L4 16")}</button>
        </header>
        <dl class="yg-reference">
          <dt>完工条件</dt><dd>从道岔向内核对，01 道的车号和顺序须与发车作业单完全一致，牵出线须清空。</dd>
          <dt>线路容量</dt><dd>牵出线容纳 3 辆。01 道容纳 5 辆，02 道、03 道各容纳 3 辆。</dd>
        </dl>
        <section aria-live="polite" aria-atomic="true">
          <div class="yg-stage-heading"><h3></h3></div>
          <p class="yg-copy"></p>
        </section>
        <figure class="yg-board">
          <svg class="yg-diagram" viewBox="0 0 450 145" role="img">
            <path class="yg-track" d="M15 56H430M15 61H430M182 56l50 50h198M182 61l50 50h198"/>
            <path class="yg-track" d="M15 50v17M430 50v17M430 100v17"/>
            <text class="yg-track-text" x="13" y="23">牵出线</text>
            <text class="yg-track-text" x="389" y="43">01 道</text>
            <text class="yg-track-text" x="389" y="94">02 道</text>
            <path d="M169 86l12-18" fill="none" stroke="#ac3c26" stroke-width="1.4"/>
            <text class="yg-junction" x="137" y="102">道岔</text>
            ${wagon("01", "#a04632")}${wagon("02", "#3b645f")}
          </svg>
        </figure>
        <div class="yg-controls">
          <span class="yg-pages" aria-hidden="true"></span>
          <div class="yg-page-nav">
            <button type="button" class="yg-prev">${icon("M12.5 4l-6 6 6 6")}上一步</button>
            <button type="button" class="yg-next"><span></span>${icon("M7.5 4l6 6-6 6")}</button>
          </div>
        </div>
      </div>`;

    const find = selector => dialog.querySelector(selector);
    const previous = find(".yg-prev");
    const next = find(".yg-next");
    const title = find("#yg-title");
    const cars = [...dialog.querySelectorAll(".yg-car")];

    function positionCars(track, oldTrack) {
      cars.forEach((car, index) => {
        const laneX = 244 + 48 * index;
        const headX = 54 + 48 * index;
        const x = track === "head" ? headX : laneX;
        const y = track === "02" ? 106 : 56;
        const translate = (along, height) => `translate(${along}px, ${height}px)`;
        car.getAnimations().forEach(animation => animation.cancel());
        car.style.transform = translate(x, y);
        if (!oldTrack || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
        const branch = track === "02" || oldTrack === "02";
        const path = [[headX, 56], [160, 56], [210, branch ? 106 : 56], [laneX, branch ? 106 : 56]];
        if (track === "head") path.reverse();
        const frames = path.map(([along, height]) => ({
          transform: translate(along, height),
          offset: Math.abs(along - path[0][0]) / (laneX - headX)
        }));
        car.animate(frames, {duration: 500, easing: "ease-in-out"});
      });
    }

    function render(oldStep) {
      const page = pages[step];
      find(".yg-stage-heading h3").textContent = page.title;
      find(".yg-copy").textContent = page.body;
      find(".yg-diagram").setAttribute("aria-label", page.description);
      positionCars(page.track, pages[oldStep]?.track);
      find(".yg-pages").textContent = `${step + 1} / ${pages.length}`;
      find(".yg-next span").textContent = step === pages.length - 1 ? "返回调车场" : "下一步";
      if (step === 0 && previous === document.activeElement) next.focus();
      previous.disabled = step === 0;
    }

    function open() {
      if (dialog.open) return;
      returnFocus = document.activeElement instanceof HTMLElement && document.activeElement !== document.body
        ? document.activeElement : opener;
      dialog.showModal();
      title.focus({ preventScroll: true });
      dialog.scrollTop = 0;
    }

    function close() {
      if (dialog.open) dialog.close();
    }

    function onBackdrop(event) {
      if (event.target !== dialog) return false;
      const {left, right, top, bottom} = dialog.getBoundingClientRect();
      return event.clientX < left || event.clientX > right || event.clientY < top || event.clientY > bottom;
    }

    previous.addEventListener("click", () => {
      if (step === 0) return;
      step--;
      render(step + 1);
    });
    next.addEventListener("click", () => {
      if (step === pages.length - 1) close();
      else {
        step++;
        render(step - 1);
      }
    });
    opener.addEventListener("click", open);
    find(".yg-close").addEventListener("click", close);
    dialog.addEventListener("pointerdown", event => { startedOnBackdrop = onBackdrop(event); });
    dialog.addEventListener("click", event => { if (startedOnBackdrop && onBackdrop(event)) close(); });
    dialog.addEventListener("close", () => {
      if (!dialog.open) (returnFocus.isConnected ? returnFocus : opener).focus({ preventScroll: true });
    });
    render();
    window.YardGuide = {open, close};
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init, {once: true});
  else init();
})();
