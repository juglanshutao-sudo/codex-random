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
    } else if (which === "localConflict") {
      record.title = "未解支绳旁的差额"; cords.T1 = encode(131);
      cords.P1s1[2] = {kind: "other", raw: "双轴状，数值不明"};
    } else if (which === "localReadings") {
      record.title = "两条可核对的悬绳";
      cords.P1 = encode(101); cords.P2 = encode(101);
      cords.P1[2] = {kind:"lost"}; cords.P2[2] = {kind:"covered"};
      cords.P1s1[2] = {kind:"other", raw:"外缘带环，结型不明"};
      record.relations = [{total:"P2", parts:["P1"]}, {total:"T1", parts:["P2","P1s1"]}];
    } else if (which === "raw") {
      record.title = "留下原始观察"; cords.P1[2] = {kind: "other", raw: "双轴状，外侧多一圈"};
    } else {
      record.title = "两条完好的悬绳";
    }
    return record;
  }

  // Every digit tuple forces at most one incoming carry vector. Coalesce tuples
  // with the same incoming/outgoing carries before joining decimal columns.
  function column(record, members, place, rels, details) {
    const choices = members.map(id => digits(record.cords[id][place], place));
    const transitions = new Map();
    const tuples = choices.reduce((prefixes, allowed) =>
      prefixes.flatMap(prefix => allowed.map(digit => [...prefix, digit])), [[]]);
    for (const tuple of tuples) {
        const incoming = [], outgoing = [];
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
        if (!links.has(dst)) links.set(dst, {count: 0, samples: [], sets: members.map(() => new Set())});
        const edge = links.get(dst);
        edge.count++;
        if (details) {
          if (edge.samples.length < 2) edge.samples.push(tuple);
          tuple.forEach((v, i) => edge.sets[i].add(v));
        }
      }
    return transitions;
  }

  function enumerate(record, members, relations, details) {
    const rels = relations.map(r => ({total: members.indexOf(r.total), parts: r.parts.map(id => members.indexOf(id))}));
    const zero = rels.map(() => 0).join(",");
    let states = new Map([[zero, {count: 1, samples: [members.map(() => 0)], sets: members.map(() => new Set([0]))}]]);
    for (let place = 2; place >= 0; place--) {
      const weight = 10 ** (2-place);
      const edges = column(record, members, place, rels, details);
      const next = new Map();
      for (const [src, low] of states) for (const [dst, high] of edges.get(src) || []) {
        if (!next.has(dst)) next.set(dst, {count: 0, samples: [], sets: members.map(() => new Set())});
        const full = next.get(dst);
        full.count += low.count * high.count;
        if (details) {
          for (const l of low.samples) for (const h of high.samples)
            if (full.samples.length < 2) full.samples.push(l.map((v, i) => v + weight*h[i]));
          members.forEach((_, i) => {
            for (const v of low.sets[i]) for (const digit of high.sets[i]) full.sets[i].add(v + weight*digit);
          });
        }
      }
      states = next;
    }
    return states.get(zero);
  }

  function solveGroup(record, members, relations) {
    const full = enumerate(record, members, relations, true);
    const group = {members, relations};
    if (!full) {
      let conflict = [...relations];
      for (const relation of relations) {
        const rest = conflict.filter(r => r !== relation);
        if (!enumerate(record, members, rest, false)) conflict = rest;
      }
      return {...group, status:"conflict", count:0, witnesses:[], conflict};
    }
    const filtered = Object.fromEntries(members.map((id,i) => [id,[...full.sets[i]].sort((a,b) => a-b)]));
    const witnesses = full.samples.map(s => Object.fromEntries(members.map((id,i) => [id,s[i]])));
    return {...group, status:full.count === 1 ? "unique":"multiple", count:full.count, filtered, witnesses};
  }

  function solve(record) {
    validate(record);
    const domains = Object.fromEntries(ids.map(id => [id, candidates(record.cords[id])]));
    const unresolved = ids.flatMap(id => record.cords[id].flatMap((k, i) => digits(k,i).length ? [] : [{id, i}]));
    const readable = ids.filter(id => domains[id].length);
    const known = record.relations.filter(r => [r.total,...r.parts].every(id => domains[id].length));
    const deferred = record.relations.filter(r => !known.includes(r));
    // Fully readable equations connect their members. An unresolved equation
    // remains an explicit pending obligation and cannot merge their readings.
    const unassigned = new Set(readable);
    const groups = [];
    while (unassigned.size) {
      const seed = unassigned.values().next().value;
      const members = new Set([seed]);
      const relations = new Set();
      for (const id of members) {
        unassigned.delete(id);
        for (const relation of known) {
          const scope = [relation.total, ...relation.parts];
          if (!scope.includes(id)) continue;
          relations.add(relation);
          for (const other of scope) members.add(other);
        }
      }
      groups.push(solveGroup(record, ids.filter(id => members.has(id)), [...relations]));
    }
    const common = {domains, unresolved, deferred, groups};
    const contradiction = groups.find(g => g.status === "conflict");
    if (contradiction) return {...common, status:"conflict", count:0, witnesses:[], conflict:contradiction.conflict};
    if (unresolved.length) return {...common, status:"uninterpreted", witnesses:[]};

    let count = 1, witnesses = [{}];
    for (const group of groups) {
      count *= group.count;
      witnesses = witnesses.flatMap(w => group.witnesses.map(local => ({...w, ...local}))).slice(0,2);
    }
    const filtered = Object.assign({}, ...groups.map(g => g.filtered));
    return {...common, status:count === 1 ? "unique":"multiple", count, filtered, witnesses};
  }

  function compareReading(record, values) {
    const marks = {};
    let mismatch = false, incomplete = false;
    for (const id of ids) {
      const value = values[id];
      const proposed = value == null ? null : encode(value);
      marks[id] = record.cords[id].map((k,i) => {
        const allowed = digits(k,i);
        if (!allowed.length) { incomplete = true; return "未解释"; }
        if (!proposed) { incomplete = true; return "未输入"; }
        if (!allowed.includes(digits(proposed[i],i)[0])) { mismatch = true; return "不符"; }
        return allowed.length === 1 ? "相符" : "可能";
      });
    }
    const statements = record.relations.map(relation => {
      const parts = relation.parts.map(id => values[id]), total = values[relation.total];
      if (total == null || parts.some(n => n == null)) {
        incomplete = true;
        return {relation, parts, total, matches:null};
      }
      const matches = parts.reduce((sum,n) => sum+n,0) === total;
      if (!matches) mismatch = true;
      return {relation, parts, total, matches};
    });
    return {marks, statements, status:mismatch ? "conflict" : incomplete ? "partial" : "compatible"};
  }

  return {ids, positions, unknown, digits, encode, candidates, validate, sample, solve, compareReading};
})();
if (typeof module !== "undefined") module.exports = Khipu;
