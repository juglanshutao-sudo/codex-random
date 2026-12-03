/* Finite, propositional, normal logic programs. Shared by the browser and CLI. */
"use strict";
const ReductRoom = (() => {
  const LIMIT = 12;
  const RULE_LIMIT = 160;
  const ATOM = /^[a-z][a-zA-Z0-9_]*$/;
  const unique = list => [...new Set(list)];
  const ordered = list => [...list].sort();
  function parse(source) {
    if (typeof source !== "string" || source.length > 32768) throw Error("规则文本上限为 32768 个字符。");
    const rules = [], vocabulary = new Set(), labels = new Set();
    source.split(/\r?\n/).forEach((raw, index) => {
      const line = index + 1;
      let input = raw.split("%")[0].trim();
      if (!input) return;
      const fail = msg => { throw Error("第 " + line + " 行 · " + msg); };
      if (rules.length >= RULE_LIMIT) fail("规则上限为 " + RULE_LIMIT + " 条。");
      const prefix = input.match(/^([A-Za-z][a-zA-Z0-9_-]*)\s*:(?!-)\s*/);
      const id = prefix ? prefix[1] : "L" + line;
      if (labels.has(id)) fail("编号 " + id + " 重复。");
      labels.add(id);
      if (prefix) input = input.slice(prefix[0].length);
      if (!input.endsWith(".")) fail("每条规则必须以句点结束。");
      const atom = value => {
        if (!ATOM.test(value) || value === "not") fail("无效原子「" + value + "」。原子以小写英文字母开头。");
        vocabulary.add(value); return value;
      };
      const parts = input.slice(0, -1).trim().split(":-").map(x => x.trim());
      if (parts.length > 2 || (parts.length === 1 && !parts[0])) fail("需要事实、单头规则或无头约束。");
      const head = parts[0] ? atom(parts[0]) : null;
      const pos = [], neg = [];
      if (parts[1]) for (const token of parts[1].split(",")) {
        const lit = token.trim(), d = lit.match(/^not\s+(.+)$/);
        if (d) neg.push(atom(d[1].trim())); else pos.push(atom(lit));
      }
      rules.push({id, line, source: input, head, pos: unique(pos), neg: unique(neg)});
    });
    return {rules, atoms: ordered(vocabulary)};
  }
  function candidateList(values, atoms) {
    if (!Array.isArray(values)) throw Error("候选必须是原子列表。");
    for (const atom of values) if (!atoms.includes(atom)) throw Error("候选原子「" + atom + "」未出现在程序中。");
    return ordered(unique(values));
  }
  function plan(program, list) {
    const selected = new Set(list);
    return program.rules.map(rule => ({...rule, blockedBy: rule.neg.filter(x => selected.has(x))}));
  }
  function fixedPoint(active) {
    const known = new Set(), rounds = [], witnesses = new Map();
    while (true) {
      const fresh = new Map();
      for (const rule of active) {
        if (rule.head === null || known.has(rule.head) || !rule.pos.every(x => known.has(x))) continue;
        if (!fresh.has(rule.head)) fresh.set(rule.head, []);
        fresh.get(rule.head).push({id:rule.id, line:rule.line, premises:rule.pos});
      }
      if (!fresh.size) break;
      const round = [...fresh.keys()].sort().map(atom => ({atom, by:fresh.get(atom)}));
      rounds.push(round);
      for (const node of round) {
        known.add(node.atom);
        witnesses.set(node.atom, {round:rounds.length, by:node.by});
      }
    }
    return {known, rounds, witnesses};
  }
  function inspect(program, values) {
    const candidate = candidateList(values, program.atoms), assumed = new Set(candidate);
    const rules = plan(program, candidate), active = rules.filter(r => !r.blockedBy.length);
    const {known, rounds, witnesses} = fixedPoint(active);
    const violated = set => active.filter(r => r.head === null && r.pos.every(x => set.has(x))).map(r => ({id:r.id,line:r.line}));
    const candidateViolations = violated(assumed), closureViolations = violated(known);
    const extra = ordered(known).filter(x => !assumed.has(x)).map(atom => ({atom, ...witnesses.get(atom)}));
    const unsupported = candidate.filter(x => !known.has(x)).map(atom => ({
      atom, producers: rules.filter(r => r.head === atom).map(r => ({
        id:r.id, line:r.line, blockedBy:r.blockedBy, missing:r.pos.filter(x => !known.has(x))
      }))
    }));
    // In a normal reduct, the least headed-rule closure is contained in every
    // model. If the candidate satisfies all constraints, so does that subset.
    const violatedRules = active.filter(rule =>
      rule.pos.every(atom => assumed.has(atom)) && (rule.head === null || !assumed.has(rule.head))
    ).map(rule => ({id:rule.id, line:rule.line, head:rule.head, premises:rule.pos}));
    let minimality;
    if (violatedRules.length) {
      minimality = {kind:"not_model", violatedRules};
    } else if (unsupported.length) {
      minimality = {kind:"proper_submodel", subset:ordered(known), removed:unsupported.map(node => node.atom)};
    } else {
      minimality = {kind:"least_model"};
    }
    return {candidate, stable:minimality.kind === "least_model", minimality,
      closure:ordered(known), rules, rounds, extra, unsupported, candidateViolations, closureViolations};
  }
  function enumerate(program) {
    const {atoms, rules} = program;
    if (atoms.length > LIMIT) return {status:"limit", limit:LIMIT, checked:0, models:null, necessary:null, possible:null};
    const bit = new Map(atoms.map((atom,i) => [atom, 1 << i]));
    const mask = xs => xs.reduce((acc,x) => acc | bit.get(x), 0);
    const compiled = rules.map(r => ({head: bit.get(r.head) || 0, pos:mask(r.pos), neg:mask(r.neg)}));
    const models = [], checked = 1 << atoms.length;
    let intersection = checked - 1, union = 0;
    const unpack = bits => atoms.filter(x => bits & bit.get(x));
    for (let candidate = 0; candidate < checked; candidate++) {
      const active = compiled.filter(r => !(r.neg & candidate));
      let closure = 0, old;
      do {
        old = closure;
        for (const r of active) if ((r.pos & closure) === r.pos) closure |= r.head;
      } while (old !== closure);
      if (closure !== candidate || active.some(r => !r.head && (r.pos & closure) === r.pos)) continue;
      models.push(unpack(candidate));
      intersection &= candidate;
      union |= candidate;
    }
    return {status:models.length ? "complete" : "no_models", limit:LIMIT, checked, models,
      necessary:models.length ? unpack(intersection) : null, possible:models.length ? unpack(union) : null};
  }
  return {LIMIT, RULE_LIMIT, parse, enumerate, inspect};
})();
if (typeof module !== "undefined") module.exports = ReductRoom;
