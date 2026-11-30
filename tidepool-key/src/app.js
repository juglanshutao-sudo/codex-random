(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const {species, traits} = TideKey;
  const specimens = new Map(species.map(s => [s.id, s]));
  const characters = new Map(traits.map(t => [t.id, t]));
  const deck = species.map(specimen => specimen.id);
  const observations = {
    crab:"扁圆的背甲两侧伸出多条分节的足，前方是一对有开合钳尖的大螯。",
    star:"从中央向外辐射出五条宽腕，逐渐收成尖端；表面有纹点。",
    jelly:"一顶圆拱状的伞盖，伞缘下有几条长短不一的丝状触手。",
    limpet:"单个硬壳像斗笠，尖顶两侧向下延展，从顶端到宽阔底沿有突起的壳棱。",
    anemone:"低矮的柱体顶部有一圈伸出的触手，围着中央口盘。",
    kelp:"数片宽而扁长的叶片状藻体从同一处基部伸出，向一侧弯曲。"
  };
  const plateInk = {ink:"#f2e4c5", accent:"#dd7955", paper:"#193e43"};
  const miniInk = {ink:"#204749", accent:"#ba5638", paper:"#eee7d6"};
  let enabled = new Set(traits.map(t => t.id));
  let root = TideKey.build(enabled);
  let record = [];
  let sample = 0;
  let diagram = "";

  function drawing(id, palette, label = "") {
    const semantics = label ? `role="img" aria-label="${label}"` : 'aria-hidden="true"';
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 100" ${semantics}>${TideArt.draw(id,palette)}</svg>`;
  }

  const candidateElements = new Map();
  for (const specimen of species) {
    const card = document.createElement("div");
    card.className = "candidate";
    card.dataset.id = specimen.id;
    const swatch = document.createElement("span");
    swatch.className = "swatch";
    swatch.innerHTML = drawing(specimen.id, miniInk);
    const label = document.createElement("span");
    label.textContent = specimen.name;
    const state = document.createElement("small");
    card.append(swatch, label, state);
    $("candidates").append(card);
    candidateElements.set(specimen.id, {card, state});
  }

  function showPlate() {
    const id = deck[sample];
    $("specimen-code").textContent = `PLATE ${String(sample + 1).padStart(2,"0")} / 06`;
    $("specimen").dataset.specimen = id;
    $("specimen").innerHTML = drawing(id, plateInk, observations[id]);
  }

  function renderTrail() {
    const list = $("trail");
    list.replaceChildren();
    $("empty-trail").hidden = record.length > 0;
    record.forEach(({trait, answer}, i) => {
      const li = document.createElement("li");
      const b = document.createElement("button");
      b.textContent = `${characters.get(trait).label} · ${answer ? "是" : "否"}`;
      b.title = "回到这个判断";
      b.setAttribute("aria-label",`回到第 ${i+1} 问，${b.textContent}`);
      b.onclick = () => { record = record.slice(0,i); renderField(); focusDecision(); };
      li.append(b);
      list.append(li);
    });
  }

  const currentNode = () => record.reduce((node, entry) => entry.answer ? node.yes : node.no, root);

  function focusDecision() {
    $("question").focus({preventScroll:true});
  }

  function renderField() {
    const target = specimens.get(deck[sample]);
    const node = currentNode();
    const trait = characters.get(node.trait);
    const result = trait ? "asking" : !node.ids.includes(target.id) ? "incorrect" : node.ids.length === 1 ? "correct" : "ambiguous";
    $("decision").dataset.result = result;
    $("question").dataset.trait = node.trait || "";
    $("answers").hidden = !trait;
    $("back").disabled = record.length === 0;
    $("plate-caption").textContent = trait ? "待鉴定标本" : result === "ambiguous" ? "特征不足，保留候选" : `${target.name}  /  ${target.english}`;
    $("remaining").textContent = `${node.ids.length} / 6 件保留`;
    $("step").textContent = trait ? `第 ${record.length + 1} 问` : `${record.length} 次判断`;

    if (trait) {
      $("qstatus").textContent = "观察问题";
      $("question").textContent = trait.question;
      $("hint").textContent = trait.hint;
    } else if (result === "correct") {
      $("qstatus").textContent = "鉴定吻合";
      $("question").textContent = `这是${target.name}。`;
      $("hint").textContent = target.note;
    } else if (result === "incorrect") {
      const mismatched = record.findIndex(r => characters.get(r.trait).yes.includes(target.id) !== r.answer);
      $("qstatus").textContent = "需要复查";
      $("question").textContent = "再看一次图版。";
      const predicted = node.ids.map(id => specimens.get(id).name).join("、");
      $("hint").textContent = `你的记录指向${predicted}，图中画的是${target.name}。点击下方第 ${mismatched+1} 条记录，再观察「${characters.get(record[mismatched].trait).label}」。`;
    } else {
      $("qstatus").textContent = "特征不足";
      $("question").textContent = `还有 ${node.ids.length} 件无法区分。`;
      $("hint").textContent = "所选特征在这些图版上的答案完全相同。到「检索图谱」增加可用特征，再从第一问观察。";
    }
    for (const {id} of species) {
      const {card, state} = candidateElements.get(id);
      const kept = node.ids.includes(id);
      card.classList.toggle("out", !kept);
      card.classList.toggle("matched", result === "correct" && kept);
      state.textContent = !kept ? "排除" : result === "correct" ? "吻合" : "候选";
    }
    renderTrail();
  }

  function answer(value) {
    const node = currentNode();
    if (!node.trait) return;
    record.push({trait:node.trait, answer:value});
    renderField();
    focusDecision();
  }
  $("question").tabIndex = -1;
  $("yes").onclick = () => answer(true);
  $("no").onclick = () => answer(false);
  $("back").onclick = () => { record.pop(); renderField(); focusDecision(); };
  $("next").onclick = () => {
    sample = (sample + 1) % deck.length;
    record = [];
    showPlate();
    renderField();
    focusDecision();
  };

  // Assign step numbers in yes-first preorder for the screen-reader version.
  function readableKey(node, items) {
    if (!node.trait) return node.ids.map(id => specimens.get(id).name).join("、");
    const number = items.length + 1;
    const step = document.createElement("li");
    items.push(step);
    const yes = readableKey(node.yes,items);
    const no = readableKey(node.no,items);
    step.textContent = `${characters.get(node.trait).question} 是 → ${yes}。否 → ${no}。`;
    return `第 ${number} 问`;
  }

  function renderTree() {
    diagram = TideChart.svg(root);
    $("chart").innerHTML = diagram;
    const {mean,depth,unresolved} = TideKey.metrics(root);
    const measures = [
      ["可单独鉴定", `${species.length - unresolved} / 6 件`],
      ["平均判断", `${Number(mean.toFixed(2))} 问`],
      ["最长路径", `${depth} 问`]
    ];
    $("metrics").replaceChildren(...measures.map(([label,value]) => {
      const item = document.createElement("span");
      const b = document.createElement("b"); b.textContent = value;
      item.append(label + " ",b);
      return item;
    }));
    const items = [];
    const result = readableKey(root,items);
    if (!items.length) {
      const item = document.createElement("li");
      item.textContent = "没有可用的区分特征，保留 " + result + "。";
      items.push(item);
    }
    $("branches").replaceChildren(...items);
    for (const button of $("trait-options").children) button.setAttribute("aria-pressed", enabled.has(button.dataset.trait));
    $("all").disabled = enabled.size === traits.length;
    $("only-dome").disabled = enabled.size === 1 && enabled.has("dome");
  }

  function rebuild() {
    root = TideKey.build(enabled);
    record = [];
    renderTree();
    renderField();
  }
  for (const trait of traits) {
    const b = document.createElement("button");
    b.dataset.trait = trait.id;
    b.className = "trait";
    b.textContent = trait.label;
    b.title = trait.question;
    b.onclick = () => {
      if (enabled.has(trait.id)) enabled.delete(trait.id);
      else enabled.add(trait.id);
      rebuild();
    };
    $("trait-options").append(b);
  }
  document.querySelector(".branch-list").open = window.matchMedia("(max-width: 760px)").matches;
  $("only-dome").onclick = () => { enabled = new Set(["dome"]); rebuild(); };
  $("all").onclick = () => { enabled = new Set(traits.map(t => t.id)); rebuild(); };
  function switchMode(tree) {
    $("tree").hidden = !tree;
    $("field").hidden = tree;
    $("field-tab").setAttribute("aria-pressed",!tree);
    $("tree-tab").setAttribute("aria-pressed",tree);
  }
  $("field-tab").onclick = () => switchMode(false);
  $("tree-tab").onclick = () => switchMode(true);
  function preparePrint() { $("print-sheet").innerHTML = diagram; }
  window.addEventListener("beforeprint",preparePrint);
  $("print").onclick = () => { preparePrint(); window.print(); };
  $("export").onclick = () => {
    const url = URL.createObjectURL(new Blob([diagram],{type:"image/svg+xml;charset=utf-8"}));
    const a = document.createElement("a");
    a.href = url; a.download = `潮间检索簿-${enabled.size}项特征.svg`;
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url),2000);
  };
  showPlate();
  rebuild();
})();
