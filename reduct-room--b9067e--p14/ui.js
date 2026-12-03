"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const examples = {
    dispatch: "F1: logged.\nR2: release :- logged, not hold.\nR3: hold :- logged, not release.\nR4: dispatch :- release.\nC5: :- hold, dispatch.",
    lecture: "R1: p :- p.\nR2: q :- not p.",
    odd: "R1: a :- not a.",
    empty: ""
  };
  const key = "reduct-room-session-v1";
  let program, results, chosen = [], dirty = false;
  const setName = list => list.length ? "{ " + list.join(", ") + " }" : "∅";
  const elem = (name, txt, cls) => {
    const node = document.createElement(name);
    if (txt !== undefined) node.textContent = txt;
    if (cls) node.className = cls;
    return node;
  };
  function notice(message) { $("saveState").textContent = message; }
  function showTrace(info) {
    const target = $("trace");
    target.replaceChildren();
    const heading = text => target.append(elem("h3", text));
    const hint = text => target.append(elem("p", text, "hint"));
    function row(label, main, detail, off = false) {
      const item = elem("div", undefined, "traceRow" + (off ? " off" : ""));
      const body = elem("div", main);
      if (detail) body.append(elem("span", detail, "reason"));
      item.append(elem("div", label, "tag"), body);
      target.append(item);
    }
    const ref = rule => rule.id + " · 第 " + rule.line + " 行";
    heading("极小性核查");
    const certificate = info.minimality;
    if (certificate.kind === "proper_submodel") {
      row("真子模型", setName(certificate.subset) + " ⊊ " + setName(info.candidate),
        "候选满足归约。移除 " + certificate.removed.join(", ") + " 后仍满足所有保留规则与约束。");
    } else if (certificate.kind === "not_model") {
      for (const rule of certificate.violatedRules) {
        const reason = rule.premises.length ? "前提 " + rule.premises.join(", ") + " 全部成立" : "正前提为空";
        row("不满足", ref(rule), reason + (rule.head === null ? "，触发无头约束。" : "，候选缺少结论 " + rule.head + "。"));
      }
    } else {
      row("最小模型", setName(info.candidate), "候选等于从空集推出的闭包，且满足归约约束。");
    }
    if (!info.stable && (info.extra.length || info.unsupported.length)) {
      heading("差异见证");
      for (const x of info.extra) row("漏选", x.atom,
        "第 " + x.round + " 轮由 " + x.by.map(ref).join("、") + " 推出。");
      for (const x of info.unsupported) {
        const reasons = x.producers.map(r => ref(r) + (r.blockedBy.length ?
          " 因假设 " + r.blockedBy.join(", ") + " 被取消" : " 缺少前提 " + r.missing.join(", ")));
        row("无支撑", x.atom, reasons.length ? reasons.join("；") : "没有规则以该原子为头。");
      }
    }
    heading("归约规则");
    if (!info.rules.length) hint("空程序没有可归约的规则。");
    for (const r of info.rules) {
      const positive = r.head !== null ? r.head + (r.pos.length ? " :- " + r.pos.join(", ") : "") + "." :
        ":-" + (r.pos.length ? " " + r.pos.join(", ") : "") + ".";
      row(r.id + " · L" + r.line, r.blockedBy.length ? r.source : positive,
        r.blockedBy.length ? "取消 · 候选含 " + r.blockedBy.join(", ") : (r.neg.length ? "保留 · 已移除默认否定" : "保留"), !!r.blockedBy.length);
    }
    heading("闭包推导");
    if (!info.rounds.length) hint("从空集出发，没有原子能被推出。");
    info.rounds.forEach((wave,i) => {
      for (const node of wave) row("第 " + (i+1) + " 轮", node.atom,
        node.by.map(r => ref(r) + (r.premises.length ? "，前提 " + r.premises.join(", ") : "，无正前提")).join("；"));
    });
    heading("约束核查");
    if (!info.rules.some(r => r.head === null)) hint("程序中没有无头约束。");
    else {
      const report = list => list.length ? "违反 " + list.map(ref).join("、") : "通过";
      row("候选集", report(info.candidateViolations));
      row("导出闭包", report(info.closureViolations));
    }
  }
  function selectAtoms(list, focus) {
    chosen = [...list].sort();
    const info = ReductRoom.inspect(program, chosen);
    for (const button of $("atoms").querySelectorAll("button")) {
      const active = chosen.includes(button.dataset.atom);
      button.setAttribute("aria-pressed", active);
      button.firstChild.textContent = active ? "✓" : "+";
    }
    for (const button of $("models").querySelectorAll("button"))
      button.setAttribute("aria-pressed", button.dataset.key === JSON.stringify(chosen));
    const modelChoice = $("modelChoice");
    if (modelChoice) modelChoice.value = info.stable ? JSON.stringify(chosen) : "";
    const verdict = $("verdict");
    verdict.className = info.stable ? "" : "bad";
    const suffix = info.candidateViolations.length && !info.extra.length && !info.unsupported.length ? " · 候选违反约束" : "";
    verdict.replaceChildren(elem("strong",info.stable ? "是稳定模型" : "不是稳定模型"),
      elem("p","候选 " + setName(chosen) + "　·　闭包 " + setName(info.closure) + suffix));
    showTrace(info);
    if (focus) focus.focus();
  }
  function render(preset) {
    for (const id of ["models","summary","atoms"]) $(id).replaceChildren();
    $("stats").textContent = program.rules.length + " 条规则 · " + program.atoms.length + " 个原子";
    $("count").textContent = results.models ? results.models.length + " 个答案" : "超出上限";
    $("scanned").textContent = results.status === "limit" ? "全枚举上限为 " + ReductRoom.LIMIT + " 个原子，仍可在候选审理中逐一检查。" : "已核查 " + results.checked + " 个候选。";
    if (results.models && results.models.length > 4) {
      const label = elem("label","选择要核查的模型","modelPicker");
      const picker = elem("select");
      picker.id = "modelChoice";
      picker.add(new Option("当前为自选候选", ""));
      picker.options[0].disabled = true;
      results.models.forEach((model,i) => {
        picker.add(new Option("M" + (i + 1) + "　" + setName(model), JSON.stringify(model)));
      });
      picker.onchange = () => {
        selectAtoms(JSON.parse(picker.value),picker);
        notice("尚未保存");
      };
      label.append(picker);
      $("models").append(label);
    } else if (results.models) results.models.forEach((model,i) => {
      const button = elem("button", undefined, "model");
      button.dataset.key = JSON.stringify(model);
      button.append(elem("span","M" + (i+1)),document.createTextNode(setName(model)));
      button.onclick = () => { selectAtoms(model,button); notice("尚未保存"); };
      $("models").append(button);
    });
    if (results.status === "no_models") $("models").append(elem("p","没有稳定模型。必然与可能原子均不定义。","hint"));
    if (results.necessary !== null) for (const [title,list] of [["必然原子",results.necessary], ["可能原子",results.possible]]) {
      const row = elem("div",undefined,"summaryRow"); row.append(elem("span",title),document.createTextNode(setName(list))); $("summary").append(row);
    }
    for (const atom of program.atoms) {
      const button = elem("button",undefined,"atom");
      button.dataset.atom = atom; button.setAttribute("aria-label",atom);
      button.append(elem("i",""),document.createTextNode(atom));
      button.onclick = () => {
        selectAtoms(chosen.includes(atom) ? chosen.filter(x => x !== atom) : [...chosen,atom],button);
        notice("尚未保存");
      };
      $("atoms").append(button);
    }
    if (!program.atoms.length) $("atoms").append(elem("span","词表为空，唯一候选为 ∅。","hint"));
    selectAtoms(preset ?? results.models?.[0] ?? []);
  }
  function pending() {
    dirty = true;
    $("error").hidden = true;
    $("stats").textContent = "规则已编辑"; $("count").textContent = "待计算"; $("scanned").textContent = "";
    for (const id of ["summary","models","atoms","trace"]) $(id).replaceChildren();
    $("verdict").className = "";
    $("verdict").replaceChildren(elem("p","计算答案后即可核查这个程序的候选。"));
    notice("尚未保存");
  }
  function run(preset) {
    try {
      program = ReductRoom.parse($("source").value);
      results = ReductRoom.enumerate(program);
      if (preset && (!Array.isArray(preset) || !preset.every(x => program.atoms.includes(x)))) preset = undefined;
      render(preset);
      $("error").hidden = true;
      dirty = false;
      return true;
    } catch (e) {
      pending(); $("error").textContent = e.message; $("error").hidden = false;
      return false;
    }
  }
  function nameExample() {
    $("example").value = Object.keys(examples).find(k => examples[k] === $("source").value) || "custom";
  }
  $("example").onchange = () => {
    if ($("example").value === "custom") return;
    $("source").value = examples[$("example").value]; notice("尚未保存"); run();
  };
  $("source").oninput = () => { nameExample(); pending(); };
  $("solve").onclick = () => run(dirty ? undefined : chosen);
  $("save").onclick = () => {
    if (dirty && !run()) return;
    try {
      localStorage.setItem(key,JSON.stringify({source:$("source").value,chosen})); notice("已保存到此浏览器");
    } catch { notice("浏览器存储不可用"); }
  };
  let preset;
  $("source").value = examples.dispatch;
  try {
    const stored = JSON.parse(localStorage.getItem(key));
    if (stored && typeof stored.source === "string") {
      $("source").value = stored.source; preset = stored.chosen; notice("已恢复会话");
    }
  } catch { notice("未能读取会话"); }
  nameExample(); run(preset);
})();
