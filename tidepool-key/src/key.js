(() => {
  "use strict";

  const species = [
    { id: "crab", name: "岸蟹", english: "Shore crab", note: "背甲宽而扁，两侧的步足各有几处弯折。最前面的一对螯像两把张开的钳子。" },
    { id: "limpet", name: "笠贝", english: "Limpet", note: "贝壳像一顶扣在岩石上的斗笠。壳顶略偏向一侧，隆起的细棱从顶端一直延伸到壳缘。" },
    { id: "jelly", name: "水母", english: "Jellyfish", note: "伞盖边缘呈波浪形。顺着边缘往下看，可以看见几条细长的触手，旁边还有较宽的带状口腕。" },
    { id: "star", name: "海星", english: "Sea star", note: "从中央圆盘沿着纹路往外数，这只海星有五条腕。每条腕靠近中央的部分较宽，越往末端越尖。" },
    { id: "anemone", name: "海葵", english: "Sea anemone", note: "柱状的身体附着在岩面上。顶部是一圈向外伸展的触手，中间围着口盘。" },
    { id: "kelp", name: "海带", english: "Kelp", note: "图中几片带状的藻体向水流一侧弯曲。沿着叶片状的部分往下看，可以找到附着岩面的基部。" }
  ];

  const traits = [
    { id: "appendages", label: "步足或触手", question: "能看见分节的步足，或一根根伸出的触手吗？", hint: "看看体缘有没有折成几段的脚，或从身体伸出的细软触手。海星的五条粗腕另算。", yes: ["crab", "jelly", "anemone"] },
    { id: "dome", label: "帽状轮廓", question: "主体轮廓像一顶从侧面看的帽子吗？", hint: "沿着上缘看，帽顶高起，两侧向下展开，底部有一道清楚的帽檐。", yes: ["limpet", "jelly"] },
    { id: "shell", label: "硬壳或背甲", question: "图中能辨认出坚硬的贝壳或背甲吗？", hint: "留意从壳顶散开的凸棱，或包住躯干、边缘带齿的硬甲。", yes: ["limpet", "crab"] },
    { id: "arms", label: "五条粗腕", question: "有五条从中央向外伸展、逐渐变尖的粗腕吗？", hint: "绕中央数一圈。每条腕都从较宽的基部收成一个尖端。", yes: ["star"] },
    { id: "claws", label: "成对的螯", question: "身体前方有一对带关节的大钳子吗？", hint: "顺着弯折的前肢看，末端各分成两个能合拢的钳尖。", yes: ["crab"] },
    { id: "blades", label: "叶片状藻体", question: "能看见几片像长叶子一样宽扁的藻体吗？", hint: "从附着岩面的基部往上看，宽扁的藻体像几条随水弯曲的带子。", yes: ["kelp"] },
    { id: "crown", label: "环状触手", question: "短而饱满的触手围着顶部中央排成一圈吗？", hint: "找找柱状身体的顶端。触手从中央小盘的四周向外弯曲，像花冠。", yes: ["anemone"] },
    { id: "threads", label: "细丝下垂", question: "有几缕细丝从伞盖下方垂下来吗？", hint: "顺着伞盖下缘看，几根波浪形的细丝向下拖曳，长短各异。", yes: ["jelly"] }
  ];

  function build(activeIds = traits.map(trait => trait.id)) {
    const enabled = new Set(activeIds);
    const available = traits.filter(trait => enabled.has(trait.id));
    const memo = new Map();

    function solve(ids) {
      const key = ids.join(",");
      if (memo.has(key)) return memo.get(key);

      // At a leaf, each specimen still has to be distinguished from k - 1 others.
      let best = {
        penalty: ids.length * (ids.length - 1),
        questions: 0,
        node: { ids, trait: null, yes: null, no: null }
      };

      for (const trait of available) {
        const yesIds = ids.filter(id => trait.yes.includes(id));
        const noIds = ids.filter(id => !trait.yes.includes(id));
        if (!yesIds.length || !noIds.length) continue;

        // A previously asked trait is constant in this group and cannot split it again.
        const yes = solve(yesIds);
        const no = solve(noIds);
        const penalty = yes.penalty + no.penalty;
        const questions = ids.length + yes.questions + no.questions;
        if (penalty < best.penalty || (penalty === best.penalty && questions < best.questions)) {
          best = { penalty, questions, node: { ids, trait: trait.id, yes: yes.node, no: no.node } };
        }
      }
      memo.set(key, best);
      return best;
    }

    return solve(species.map(specimen => specimen.id)).node;
  }

  function metrics(root) {
    let questions = 0;
    let depth = 0;
    let unresolved = 0;

    function visit(node, level) {
      if (node.trait === null) {
        const count = node.ids.length;
        questions += count * level;
        depth = Math.max(depth, level);
        if (count > 1) unresolved += count;
        return;
      }
      visit(node.yes, level + 1);
      visit(node.no, level + 1);
    }

    visit(root, 0);
    return { mean: questions / root.ids.length, depth, unresolved };
  }

  globalThis.TideKey = { species, traits, build, metrics };
})();
