(() => {
  'use strict';

  function walk(starts, neighbors) {
    const seen = new Set(starts);
    const pending = [...seen];
    while (pending.length) {
      const page = pending.pop();
      for (const next of neighbors[page]) {
        if (seen.has(next)) continue;
        seen.add(next);
        pending.push(next);
      }
    }
    return seen;
  }

  function analyze(pages) {
    const numbers = pages.map((_, index) => index + 1);
    // Page numbers are printed on the booklet and start at one.
    const outgoing = [[], ...pages.map(page => page.choices.map(choice => choice.to))];
    const incoming = outgoing.map(() => []);
    for (const page of numbers) {
      for (const next of outgoing[page]) incoming[next].push(page);
    }

    const fromCover = walk([1], outgoing);
    const reachable = numbers.filter(page => fromCover.has(page));
    const endings = reachable.filter(page => outgoing[page].length === 0);
    // Walking backward includes every page that can reach an ending, even through a cycle.
    const canFinish = walk(endings, incoming);
    return {
      reachable,
      unreachable: numbers.filter(page => !fromCover.has(page)),
      endings,
      trapped: reachable.filter(page => !canFinish.has(page))
    };
  }

  const api = { analyze };
  globalThis.ForkRoutes = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
