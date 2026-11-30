(() => {
  "use strict";

  const steps = [
    {
      title: "折出八个等格",
      description: "把两条长边对齐，对折后展开。再把两条短边对齐，对折后展开。将左右短边分别折到中线，压实折痕后摊平。",
      drawing: `
        <rect class="fg-paper" x="64" y="8" width="140" height="99" rx="1"/>
        <path class="fg-crease" d="M99 8v99 M134 8v99 M169 8v99 M64 57.5h140"/>
      `,
    },
    {
      title: "剪开中间两格",
      description: "把两条短边再次对齐。从折边的中点沿横向折痕剪到第一条竖折痕就停。展开纸，切口正好跨过中间两格。",
      drawing: `
        <rect class="fg-paper" x="64" y="8" width="140" height="99" rx="1"/>
        <path class="fg-crease" d="M99 8v99 M134 8v99 M169 8v99 M64 57.5h35 M169 57.5h35"/>
        <path class="fg-cut" d="M99 57.5h70"/>
        <path class="fg-cut-tick" d="M99 52.5v10 M169 52.5v10"/>
      `,
    },
    {
      title: "把切口推成菱形",
      description: "让印刷面朝外，把两条长边对齐，折成长条。让带切口的折边朝上，捏住左右两端往中间推，切口会张成菱形。",
      drawing: `
        <path class="fg-paper" d="M37 47h46l51 24 51-24h46v35h-46l-51 24-51-24H37z"/>
        <path class="fg-paper-back" d="m83 47 51-24 51 24-51 24z"/>
        <path class="fg-edge" d="m83 47 51 24 51-24 M134 71v35"/>
        <path class="fg-crease" d="M83 47v35 M185 47v35"/>
        <path class="fg-arrow" d="M10 64h19m-6-5 6 5-6 5 M258 64h-19m6-5-6 5 6 5"/>
      `,
    },
    {
      title: "拢起书页，合上封面",
      description: "继续向中间推，让菱形的两角碰到一起，从上看是十字形。找到封面，把其余书页依次绕折到封面后面，压平书脊。",
      drawing: `
        <path class="fg-paper" d="M77 18h4l2 34 34 2v4l-34 2-2 34h-4l-2-34-34-2v-4l34-2z"/>
        <path class="fg-arrow" d="M48 45c2-11 9-18 20-20m-7-3 7 3-4 7 M132 55h22m-6-5 6 5-6 5"/>
        <path class="fg-paper" d="m166 34 52-15 8 4v62l-53 15-7-4z"/>
        <path class="fg-paper" d="m166 34 52-15v62l-52 15z"/>
        <path class="fg-edge" d="m171 33 0 61 M170 97l51-14v-61"/>
        <text class="fg-cover" x="180" y="66" transform="rotate(-16 180 66)">封面</text>
      `,
    },
  ];

  function render() {
    const body = document.createElement("div");
    body.className = "fold-guide";
    body.innerHTML = `
      <p class="fg-intro">A4 横向单面打印，选择实际大小（100%），关闭页眉页脚。准备一把剪刀。</p>
      <div class="fg-legend" aria-label="图例">
        <span><i class="fg-crease-key" aria-hidden="true"></i>折痕</span>
        <span><i class="fg-cut-key" aria-hidden="true"></i>切口</span>
      </div>
      <ol class="fg-steps">
        ${steps.map((step, index) => `
          <li class="fg-step">
            <h3><span class="fg-number" aria-hidden="true">${index + 1}</span>${step.title}</h3>
            <svg class="fg-diagram" viewBox="0 0 268 115" aria-hidden="true" focusable="false">${step.drawing}</svg>
            <p>${step.description}</p>
          </li>
        `).join("")}
      </ol>
    `;
    return body;
  }

  globalThis.FoldGuide = Object.freeze({ render });
})();
