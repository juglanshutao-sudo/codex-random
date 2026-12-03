"use strict";
const Khipu = (() => {
  const ids = ["P1", "P2", "P1s1", "T1"];
  const positions = ["百位", "十位", "个位"];
  const all = Array.from({length: 10}, (_, i) => i);
  const unknown = k => k.kind === "lost" || k.kind === "covered";

  function encode(n) {
    if (!Number.isInteger(n) || n < 0 || n > 999) throw Error("输入须为 0 至 999 的整数。");
    return String(n).padStart(3, "0").split("").map((v, i) => {
      const count = Number(v);
      if (!count) return {kind: "empty"};
      if (i < 2) return {kind: "single", count};
      return count === 1 ? {kind: "eight"} : {kind: "long", count};
    });
  }

  function digits(k, i) {
    if (unknown(k)) return all;
    if (k.kind === "empty") return [0];
    if (i === 2 && k.kind === "eight") return [1];
    if ((i < 2 && k.kind === "single") || (i === 2 && k.kind === "long")) return [k.count];
    return [];
  }

  function candidates(cord) {
    return cord.reduce((prefixes, k, i) =>
      prefixes.flatMap(v => digits(k, i).map(d => v * 10 + d)), [0]);
  }

  function validate(record) {
    if (!record || record.format !== "cord-accounts/1" || typeof record.title !== "string" ||
        !record.title.trim() || record.title.length > 80) throw Error("录入单格式或标题无效。");
    if (!record.cords || Object.keys(record.cords).length !== ids.length) throw Error("需要四条教学绳的记录。");
    for (const id of ids) {
      const cord = record.cords[id];
      if (!Array.isArray(cord) || cord.length !== 3) throw Error(id + " 需要百、十、个三个位置。");
      for (const k of cord) {
        if (!k || !["empty", "lost", "covered", "eight", "single", "long", "other", "pending"].includes(k.kind))
          throw Error(id + " 出现无法读取的标记。可用 other 保存其他结型。");
        if (["single", "long"].includes(k.kind) &&
            (!Number.isInteger(k.count) || k.count < (k.kind === "long" ? 2 : 1) || k.count > 9))
          throw Error(id + " 的结数或圈数超出教学范围。");
        if (k.kind === "other" && (typeof k.raw !== "string" || !k.raw.trim() || k.raw.length > 120))
          throw Error(id + " 的其他结型需要 1–120 字原始描述。");
      }
    }
    if (!Array.isArray(record.relations) || record.relations.length > 6) throw Error("最多可声明六条汇总关系。");
    const seen = new Set();
    for (const r of record.relations) {
      if (!r || !ids.includes(r.total) || !Array.isArray(r.parts) || !r.parts.length ||
          r.parts.some(id => !ids.includes(id) || id === r.total) || new Set(r.parts).size !== r.parts.length)
        throw Error("汇总关系须有一个总绳和一至三条不同的分绳。");
      const key = r.total + ":" + [...r.parts].sort().join(",");
      if (seen.has(key)) throw Error("这条关系已经声明。");
      seen.add(key);
    }
    return record;
  }

  function sample(which = "partial") {
    const cords = Object.fromEntries(ids.map((id, i) => [id, encode([101, 29, 12, 130][i])]));
    const record = {format: "cord-accounts/1", title: "两条残缺的悬绳", cords,
      relations: [{total: "T1", parts: ["P1", "P2"]}]};
    if (which === "partial") {
      cords.P1[2] = {kind: "lost"}; cords.P2[2] = {kind: "covered"};
    } else if (which === "conflict") {
      record.title = "相差一的汇总"; cords.T1 = encode(131);
    } else if (which === "layered") {
      record.title = "支绳参与的分层账"; cords.P1 = encode(17); cords.P1s1 = encode(12);
      cords.P2 = encode(29); cords.T1 = encode(58); cords.P1s1[2] = {kind: "lost"};
      record.relations = [{total: "P2", parts: ["P1", "P1s1"]}, {total: "T1", parts: ["P2", "P1", "P1s1"]}];
    } else if (which === "raw") {
      record.title = "留下原始观察"; cords.P1[2] = {kind: "other", raw: "双轴状，外侧多一圈"};
    } else {
      record.title = "两条完好的悬绳";
    }
    return record;
  }

  // Every digit tuple forces at most one incoming carry vector. Coalesce tuples
  // with the same incoming/outgoing carries before joining decimal columns.
  function column(record, place, rels, details) {
    const choices = ids.map(id => digits(record.cords[id][place], place));
    const transitions = new Map();
    for (const a of choices[0]) for (const b of choices[1])
      for (const c of choices[2]) for (const d of choices[3]) {
        const tuple = [a,b,c,d], incoming = [], outgoing = [];
        let valid = true;
        for (const r of rels) {
          const delta = r.parts.reduce((s, ix) => s + tuple[ix], 0) - tuple[r.total];
          const carry = ((-delta % 10) + 10) % 10;
          if (carry >= r.parts.length) { valid = false; break; }
          incoming.push(carry); outgoing.push((delta + carry) / 10);
        }
        if (!valid) continue;
        const src = incoming.join(","), dst = outgoing.join(",");
        if (!transitions.has(src)) transitions.set(src, new Map());
        const links = transitions.get(src);
        if (!links.has(dst)) links.set(dst, {count: 0, samples: [], sets: ids.map(() => new Set())});
        const edge = links.get(dst);
        edge.count++;
        if (details) {
          if (edge.samples.length < 2) edge.samples.push(tuple);
          tuple.forEach((v, i) => edge.sets[i].add(v));
        }
      }
    return transitions;
  }

  function enumerate(record, relations, details) {
    const rels = relations.map(r => ({total: ids.indexOf(r.total), parts: r.parts.map(id => ids.indexOf(id))}));
    const zero = rels.map(() => 0).join(",");
    let states = new Map([[zero, {count: 1, samples: [[0,0,0,0]], sets: ids.map(() => new Set([0]))}]]);
    for (let place = 2; place >= 0; place--) {
      const weight = 10 ** (2-place);
      const edges = column(record, place, rels, details);
      const next = new Map();
      for (const [src, low] of states) for (const [dst, high] of edges.get(src) || []) {
        if (!next.has(dst)) next.set(dst, {count: 0, samples: [], sets: ids.map(() => new Set())});
        const full = next.get(dst);
        full.count += low.count * high.count;
        if (details) {
          for (const l of low.samples) for (const h of high.samples)
            if (full.samples.length < 2) full.samples.push(l.map((v, i) => v + weight*h[i]));
          ids.forEach((_, i) => {
            for (const v of low.sets[i]) for (const digit of high.sets[i]) full.sets[i].add(v + weight*digit);
          });
        }
      }
      states = next;
    }
    return states.get(zero);
  }

  function solve(record) {
    validate(record);
    const domains = Object.fromEntries(ids.map(id => [id, candidates(record.cords[id])]));
    const unresolved = ids.flatMap(id => record.cords[id].flatMap((k, i) => digits(k,i).length ? [] : [{id, i}]));
    if (unresolved.length) return {status: "uninterpreted", domains, unresolved};
    const full = enumerate(record, record.relations, true);
    if (!full) {
      let conflict = [...record.relations];
      for (const relation of record.relations) {
        const rest = conflict.filter(r => r !== relation);
        if (!enumerate(record, rest, false)) conflict = rest;
      }
      return {status: "conflict", count: 0, witnesses: [], domains, conflict};
    }
    const filtered = Object.fromEntries(ids.map((id,i) => [id,[...full.sets[i]].sort((a,b) => a-b)]));
    const witnesses = full.samples.map(s => Object.fromEntries(ids.map((id,i) => [id,s[i]])));
    return {status: full.count === 1 ? "unique" : "multiple", count: full.count, domains, filtered, witnesses};
  }

  return {ids, positions, unknown, digits, encode, candidates, validate, sample, solve};
})();
if (typeof module !== "undefined") module.exports = Khipu;
