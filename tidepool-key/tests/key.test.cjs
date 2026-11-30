const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

function loadScripts(...names) {
  const context = vm.createContext({});
  for (const name of names) {
    const filename = path.join(__dirname, "..", "src", name + ".js");
    vm.runInContext(fs.readFileSync(filename, "utf8"), context, { filename });
  }
  return context;
}

const { TideKey: key } = loadScripts("key");
const speciesIds = Array.from(key.species, specimen => specimen.id);
const traitIds = Array.from(key.traits, trait => trait.id);
const sorted = values => Array.from(values).sort();

test("six illustrated specimens and eight observable traits form a complete catalog", () => {
  assert.deepEqual(sorted(speciesIds), ["anemone", "crab", "jelly", "kelp", "limpet", "star"]);
  assert.equal(traitIds.length, 8);
  assert.equal(new Set(traitIds).size, 8);
  for (const specimen of key.species) {
    for (const field of ["name", "english", "note"]) assert.ok(specimen[field].trim());
  }
  for (const trait of key.traits) {
    for (const field of ["id", "label", "question", "hint"]) assert.ok(trait[field].trim());
    assert.ok(trait.yes.length > 0 && trait.yes.length < speciesIds.length, trait.id);
    assert.equal(new Set(trait.yes).size, trait.yes.length, trait.id);
    assert.ok(trait.yes.every(id => speciesIds.includes(id)), trait.id);
  }
});

function observationalClasses(active) {
  const groups = new Map();
  for (const id of speciesIds) {
    const signature = active.map(trait => Number(trait.yes.includes(id))).join("");
    if (!groups.has(signature)) groups.set(signature, []);
    groups.get(signature).push(id);
  }
  return sorted(Array.from(groups.values(), group => sorted(group).join(",")));
}

// Bottom-up cost oracle. Every proper child mask is numerically smaller than
// its parent. A question adds one step for each specimen still in that group.
function minimumSteps(active) {
  const population = 1 << speciesIds.length;
  const costs = Array(population).fill(0);
  const sizes = Array(population).fill(0);
  const tests = active.map(trait => trait.yes.reduce(
    (mask, id) => mask | (1 << speciesIds.indexOf(id)), 0
  ));
  for (let mask = 1; mask < population; mask++) {
    sizes[mask] = sizes[mask >> 1] + (mask & 1);
    let best = Infinity;
    for (const traitMask of tests) {
      const yes = mask & traitMask;
      const no = mask ^ yes;
      if (yes && no) best = Math.min(best, sizes[mask] + costs[yes] + costs[no]);
    }
    if (Number.isFinite(best)) costs[mask] = best;
  }
  return costs[population - 1];
}

function inspectTree(tree, active) {
  const leaves = [];
  let steps = 0;
  let depth = 0;
  let unresolved = 0;
  function visit(node, candidates, asked) {
    assert.ok(candidates.length > 0, "every branch has at least one possible specimen");
    assert.deepEqual(sorted(node.ids), sorted(candidates));
    if (node.trait === null) {
      assert.equal(node.yes, null);
      assert.equal(node.no, null);
      leaves.push(sorted(node.ids).join(","));
      steps += asked.length * candidates.length;
      depth = Math.max(depth, asked.length);
      if (candidates.length > 1) unresolved += candidates.length;
      return;
    }
    const trait = active.find(item => item.id === node.trait);
    assert.ok(trait, "only enabled traits can be asked");
    assert.ok(!asked.includes(trait.id), "a path cannot ask a question twice");
    const next = [...asked, trait.id];
    visit(node.yes, candidates.filter(id => trait.yes.includes(id)), next);
    visit(node.no, candidates.filter(id => !trait.yes.includes(id)), next);
  }
  visit(tree, speciesIds, []);
  return { leaves: sorted(leaves), steps, depth, unresolved };
}

test("every one of the 256 selections identifies all distinguishable groups at minimum mean cost", () => {
  for (let mask = 0; mask < (1 << traitIds.length); mask++) {
    const active = Array.from(key.traits).filter((_, i) => mask & (1 << i));
    const ids = active.map(trait => trait.id);
    const tree = key.build(ids);
    const result = inspectTree(tree, active);
    const selection = "enabled traits: " + (ids.join(", ") || "(none)");
    assert.deepEqual(result.leaves, observationalClasses(active), selection);
    assert.equal(result.steps, minimumSteps(active), selection);
    assert.deepEqual({ ...key.metrics(tree) }, {
      mean: result.steps / speciesIds.length,
      depth: result.depth,
      unresolved: result.unresolved
    }, selection);
    assert.deepEqual(key.build([...ids].reverse()), tree, selection);
  }
});

test("all traits identify every specimen in at most three questions", () => {
  const scores = key.metrics(key.build(traitIds));
  assert.equal(scores.mean, 16 / 6);
  assert.equal(scores.depth, 3);
  assert.equal(scores.unresolved, 0);
});

function valuesOf(svg, attribute) {
  return Array.from(svg.matchAll(new RegExp("\\s" + attribute + "=(['\"])(.*?)\\1", "g")), match => match[2]);
}

test("standalone A4 SVG shows the active decisions and every resulting group", () => {
  const { TideChart } = loadScripts("key", "art", "chart");
  for (const ids of [traitIds, [traitIds[0]], []]) {
    const tree = key.build(ids);
    const svg = TideChart.svg(tree);
    const root = svg.match(/<svg\b[^>]*>/)?.[0];
    assert.ok(root);
    assert.deepEqual(valuesOf(root, "xmlns"), ["http://www.w3.org/2000/svg"]);
    assert.deepEqual(
      sorted([...valuesOf(root, "width"), ...valuesOf(root, "height")]),
      ["210mm", "297mm"]
    );
    const withoutNamespaces = svg.replace(/\sxmlns(?::[\w-]+)?=(["']).*?\1/g, "");
    assert.doesNotMatch(withoutNamespaces, /(?:https?:)?\/\//i);
    for (const match of svg.matchAll(/\b(?:href|src)=(["'])(.*?)\1/g)) {
      assert.match(match[2], /^(?:#|data:)/);
    }
    for (const match of svg.matchAll(/url\(\s*["']?([^'")\s]+)["']?\s*\)/gi)) {
      assert.match(match[1], /^(?:#|data:)/);
    }

    const active = Array.from(key.traits).filter(trait => ids.includes(trait.id));
    const groups = valuesOf(svg, "data-result").map(value => sorted(value.split(/\s+/)).join(","));
    assert.deepEqual(sorted(groups), observationalClasses(active));
    assert.deepEqual(sorted(valuesOf(svg, "data-specimen")), sorted(speciesIds));
    const plainText = svg.replace(/<[^>]+>/g, "").replace(/\s/g, "");
    for (const specimen of key.species) assert.ok(plainText.includes(specimen.name), specimen.id);
    const questions = [];
    function checkLabels(node) {
      if (!node.trait) return;
      questions.push(node.trait);
      const trait = active.find(item => item.id === node.trait);
      assert.ok(plainText.includes(trait.label) || plainText.includes(trait.question), trait.id);
      checkLabels(node.yes);
      checkLabels(node.no);
    }
    checkLabels(tree);
    assert.deepEqual(sorted(valuesOf(svg, "data-trait")), sorted(questions));
  }
});
