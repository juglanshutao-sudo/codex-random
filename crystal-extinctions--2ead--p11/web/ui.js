"use strict";
const byId = id => document.getElementById(id);
const labels = {present:"有反射", centering:"中心化消光", motif:"基元相消", both:"双重消光"};
const reasons = {present:"两个因子均非零，振幅由它们的乘积给出。",centering:"中心化平移的相位和为零。保留此中心化时，改变基元权重仍然消光。",motif:"中心化允许此反射，给定基元的散射贡献之和恰好为零。",both:"中心化平移与基元的贡献分别求和后均为零。"};
const roots = ["1","i","−1","−i"];
function verdict(r) {
  const label = r.origin && r.cause === "present" ? "非零" : labels[r.cause];
  return r.origin ? "原点直射项 · " + label : label;
}
let sequence = 0, report, example;
let experiment = null;
let baselineReady = false;
function clearExperiment() {
  experiment = null;
  byId("comparison").hidden = true;
  byId("compare-stop").hidden = true;
  byId("compare-status").textContent = "";
  byId("compare-status").dataset.error = "false";
}
const node = (tag, text) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  return el;
};
function status(text, error = false) {
  for (const id of ["status", "editStatus"]) {
    byId(id).textContent = text;
    byId(id).dataset.error = String(error);
  }
}
function dirty(event) {
  ++sequence;
  baselineReady = false;
  byId("compare-run").disabled = true;
  byId("comparison").hidden = true;
  if (!event || !["h","k","l"].includes(event.target.id)) clearExperiment();
  byId("compare-status").textContent = "先应用当前输入，再比较相同 hkl 的权重。";
  byId("export").disabled = true;
  status("输入已更改，请重新计算。");
}
function addAtom(atom) {
  const row = node("div");
  row.className = "atom";
  const values = [atom.label, ...atom.xyz, atom.weight];
  ["原子名","x","y","z","权重"].forEach((name, i) => {
    const label = node("label", name), input = node("input");
    input.value = values[i];
    input.setAttribute("aria-label", name);
    input.maxLength = i === 0 ? 24 : 20;
    label.append(input); row.append(label);
  });
  const remove = node("button", "移除");
  remove.type = "button"; remove.className = "remove";
  remove.addEventListener("click", () => { row.remove(); dirty(); });
  row.append(remove); byId("atoms").append(row);
}
function complex([real, imag]) {
  if (imag === "0") return real;
  const sign = imag.startsWith("-");
  const magnitude = sign ? imag.slice(1) : imag;
  const imaginary = (magnitude === "1" ? "" : magnitude) + "i";
  return real === "0" ? (sign ? "−" : "") + imaginary : real + (sign ? " − " : " + ") + imaginary;
}
function ledger(id, terms) {
  const table = node("table"), head = node("tr");
  ["项","分数坐标","权重","相位","贡献"].forEach(x => head.append(node("th", x)));
  table.createTHead().append(head);
  const body = table.createTBody();
  for (const term of terms) {
    const row = body.insertRow();
    [term.label,term.xyz.join(", "),term.weight,roots[term.quarter_phase],complex(term.value)].forEach(x => row.append(node("td",x)));
  }
  byId(id).replaceChildren(table);
}
function showPlot(rows, selected) {
  const plot = byId("plot");
  plot.replaceChildren();
  for (const row of rows) {
    const [h,k,l] = row.hkl;
    if (h === -4) {
      const tick = node("span", k); tick.className = "tick"; plot.append(tick);
    }
    const button = node("button");
    button.type = "button"; button.className = "point";
    button.dataset.h = h; button.dataset.k = k;
    const active = h === selected[0] && k === selected[1];
    button.setAttribute("aria-pressed", String(active));
    button.tabIndex = active ? 0 : -1;
    const desc = "(" + [h,k,l].join(", ") + ") · " + verdict(row) + " · |F|² = " + row.intensity;
    button.setAttribute("aria-label", desc); button.title = desc;
    const glyph = node("i"); glyph.className = row.cause; button.append(glyph);
    button.addEventListener("click", async () => {
      byId("h").value = h; byId("k").value = k; byId("l").value = l;
      await calculate();
      plot.querySelector('[aria-pressed="true"]')?.focus({preventScroll:true});
    });
    plot.append(button);
  }
  if (!plot.querySelector('button[tabindex="0"]')) plot.querySelector("button").tabIndex = 0;
  for (const h of ["",-4,-3,-2,-1,0,1,2,3,4]) {
    const tick = node("span", h); tick.className = "tick"; plot.append(tick);
  }
}
byId("plot").addEventListener("keydown", event => {
  const moves = {ArrowUp:[0,1], ArrowDown:[0,-1], ArrowLeft:[-1,0], ArrowRight:[1,0]};
  if (!moves[event.key] || !event.target.matches("button")) return;
  event.preventDefault();
  const [dx,dy] = moves[event.key];
  const h = Number(event.target.dataset.h) + dx, k = Number(event.target.dataset.k) + dy;
  byId("plot").querySelector('[data-h="'+h+'"][data-k="'+k+'"]')?.focus();
});
function render(data) {
  const r = data.reflection;
  byId("hklOut").textContent = "(" + r.hkl.join(" ") + ")";
  byId("layer").textContent = "l = " + r.hkl[2];
  byId("verdict").textContent = verdict(r);
  byId("reason").textContent = reasons[r.cause];
  byId("quick-hkl").textContent = "(" + r.hkl.join(" ") + ")";
  byId("quick-cause").textContent = verdict(r);
  byId("quick-symbol").className = r.cause;
  byId("quick-values").textContent = "C = " + complex(r.C) + "   B = " + complex(r.B) + "   |F|² = " + r.intensity;
  byId("origin").textContent = r.origin ? "000 对应前向散射，实验中通常由束挡遮蔽。" : "";
  for (const factor of ["C","B","F"]) byId(factor).textContent = complex(r[factor]);
  byId("intensity").textContent = r.intensity;
  ledger("cterms", r.centering_terms); ledger("bterms", r.motif_terms);
  showPlot(data.section, r.hkl);
}
async function calculate() {
  const ticket = ++sequence;
  const requestedExperiment = experiment;
  byId("comparison").hidden = true;
  byId("export").disabled = true; status("正在计算…");
  const atoms = Array.from(byId("atoms").children, row => {
    const v = Array.from(row.querySelectorAll("input"), input => input.value);
    return {label:v[0],xyz:v.slice(1,4),weight:v[4]};
  });
  const hkl = ["h","k","l"].map(name => byId(name).value.trim());
  try {
    const response = await fetch("/compute", {method:"POST", headers:{"Content-Type":"application/json"},body:JSON.stringify({cell:{centering:byId("center").value,atoms},hkl,...(experiment ? {contrast:experiment} : {})})});
    const data = await response.json();
    if (ticket !== sequence) return;
    if (!response.ok) throw Error(data.error || "计算失败。");
    report = data; render(data);
    baselineReady = true;
    byId("compare-run").disabled = false;
    const selectedSite = byId("compare-site").value || String(Math.min(2,atoms.length));
    byId("compare-site").replaceChildren(...atoms.map((a,i) => {
      const opt = node("option", (i+1) + " · " + a.label); opt.value = i+1; return opt;
    }));
    byId("compare-site").value = Number(selectedSite) <= atoms.length ? selectedSite : "1";
    byId("compare-status").textContent = "";
    byId("compare-status").dataset.error = "false";
    if (data.contrast && requestedExperiment === experiment) renderComparison(data.contrast);
    status(Math.abs(Number(hkl[0]))>4 || Math.abs(Number(hkl[1]))>4 ? "已计算，所选反射在当前图幅之外。" : "已计算");
    byId("export").disabled = false;
  } catch (error) {
    if (ticket !== sequence) return;
    status("未应用 · " + error.message, true);
    if (experiment) {
      byId("compare-status").textContent = error.message;
      byId("compare-status").dataset.error = "true";
      byId("comparison").hidden = true;
      byId("compare-stop").hidden = false;
    }
  }
}
byId("export").addEventListener("click", () => {
  if (!report) return;
  const header = "h,k,l,C_re,C_im,B_re,B_im,F_re,F_im,I,cause,origin";
  const lines = report.section.map(r => [...r.hkl,...r.C,...r.B,...r.F,r.intensity,r.cause,+r.origin].join(","));
  const url = URL.createObjectURL(new Blob([[header,...lines,""].join("\n")], {type:"text/csv;charset=utf-8"}));
  const a = node("a"); a.href = url; a.download = "section-l"+report.reflection.hkl[2]+".csv"; a.click();
  setTimeout(() => URL.revokeObjectURL(url),5000);
});
byId("atoms").addEventListener("input", dirty); byId("probe").addEventListener("input", dirty);
byId("probe").addEventListener("submit", event => {event.preventDefault(); calculate();});
byId("add").addEventListener("click", () => {
  const n = byId("atoms").children.length;
  if (n >= 24) { status("最多可添加 24 个点散射体。",true); return; }
  addAtom({label:"A"+(n+1),xyz:["0","0","0"],weight:"1"}); dirty();
  byId("atoms").lastElementChild.querySelector("input").focus();
});
function reset() {
  clearExperiment();
  byId("compare-site").replaceChildren();
  byId("compare-weight").value = "1/2";
  byId("center").value = example.centering; byId("atoms").replaceChildren(); example.atoms.forEach(addAtom);
  ["h","k","l"].forEach((id,i) => { byId(id).value = [2,0,0][i]; });
  return calculate();
}
function renderComparison(pair) {
  byId("comparison").hidden = false;
  byId("compare-stop").hidden = false;
  byId("compare-id").textContent = "(" + pair.hkl.join(" ") + ") · " + pair.site + " · " + pair.label;
  const a = pair.before, b = pair.after;
  const rows = [["散射权重",pair.before_weight,pair.after_weight],
    ["中心化 C",complex(a.C),complex(b.C)],["基元 B",complex(a.B),complex(b.B)],
    ["总振幅 F",complex(a.F),complex(b.F)],["强度 |F|²",a.intensity,b.intensity],
    ["判定",verdict(a),verdict(b)]];
  byId("compare-data").replaceChildren(...rows.map(([name,x,y]) => {
    const row = node("tr"), heading = node("th",name); heading.scope = "row";
    row.append(heading,node("td",x),node("td",y)); return row;
  }));
  byId("compare-delta").textContent = "所选点相位 " + roots[pair.quarter_phase] +
    "，ΔB = " + complex(pair.delta_B) + "，ΔF = C × ΔB = " + complex(pair.delta_F) + "。";
}
byId("compare-run").disabled = true;
byId("compare-form").addEventListener("submit", event => {
  event.preventDefault();
  if (!baselineReady) return;
  experiment = {site:Number(byId("compare-site").value),weight:byId("compare-weight").value};
  calculate();
});
byId("compare-form").addEventListener("input", () => {
  clearExperiment();
  byId("compare-status").textContent = "试验参数已更改，请重新比较。";
});
byId("compare-stop").addEventListener("click", () => {clearExperiment(); calculate();});
byId("reset").addEventListener("click", () => { if (example) reset(); });
byId("export").disabled = true;
fetch("/example.json").then(response => response.json()).then(data => {example = data; return reset();}).catch(() => status("读取样本失败，请刷新重试。",true));
