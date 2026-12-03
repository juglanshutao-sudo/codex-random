"use strict";

const DistrictMath = (() => {
  const zero = n => Array(n).fill(0);
  const total = b => b.reduce((a, v) => a + v, 0);
  function move(graph, balance, vertex, sign) {
    const next = balance.slice();
    next[vertex] += graph[vertex].length * sign;
    for (const neighbor of graph[vertex]) next[neighbor] -= sign;
    return next;
  }

  // Root 0 is an accounting reference. Every move here stays reversible.
  function solve(graph, balance) {
    const n = graph.length, potential = zero(n);
    let reduced = balance.slice(), order;
    function step(i, sign) {
      reduced = move(graph, reduced, i, sign);
      potential[i] += sign;
    }
    for (;;) {
      const i = reduced.findIndex((v, i) => i > 0 && v < 0);
      if (i < 0) break;
      step(i, 1);
    }
    for (;;) {
      order = [0];
      const burned = new Set(order);
      for (let k = 0; k < order.length; k++) {
        for (const i of graph[order[k]]) {
          if (burned.has(i)) continue;
          const incoming = graph[i].filter(v => burned.has(v)).length;
          if (incoming <= reduced[i]) continue;
          burned.add(i);
          order.push(i);
        }
      }
      if (order.length === n) break;
      for (let i = 1; i < n; i++) if (!burned.has(i)) step(i, -1);
    }
    const moves = movesFromCounts(center(potential));
    return {ok:reduced[0]>=0,reduced,potential,order,moves};
  }

  // Adding a constant to every potential does not change any balance.
  function center(potential) {
    const sorted = [...potential].sort((a,b) => a-b);
    const median = sorted[Math.floor(sorted.length / 2)];
    return potential.map(v => v - median);
  }
  function movesFromCounts(counts) {
    const moves = [];
    for (const [i,count] of counts.entries()) {
      for (let j = 0; j < Math.abs(count); j++) moves.push([i,Math.sign(count)]);
    }
    return moves;
  }

  // The four boards have total assets at most five. Index effective targets once
  // per board and total, grouped by their unique q-reduced representative.
  const targetCache = new WeakMap();
  function targetClasses(graph, degree) {
    if (!targetCache.has(graph)) targetCache.set(graph,new Map());
    const byDegree = targetCache.get(graph);
    if (byDegree.has(degree)) return byDegree.get(degree);
    const classes = new Map();
    for (const target of layouts(graph.length,degree)) {
      const {reduced,potential} = solve(graph,target);
      const key = reduced.join(",");
      if (!classes.has(key)) classes.set(key,[]);
      classes.get(key).push(potential);
    }
    byDegree.set(degree,classes);
    return classes;
  }

  function shortestRoute(graph, balance, proof) {
    if (balance.every(v => v >= 0)) return [];
    const source = proof ?? solve(graph,balance);
    if (!source.ok) return null;
    const targets = targetClasses(graph,total(balance)).get(source.reduced.join(","));
    let bestCounts, bestLength = Infinity;
    for (const target of targets) {
      const counts = center(source.potential.map((v,i) => v-target[i]));
      const steps = counts.reduce((sum,v) => sum+Math.abs(v),0);
      if (steps < bestLength) {
        bestLength = steps;
        bestCounts = counts;
      }
    }
    return movesFromCounts(bestCounts);
  }

  function route(graph, balance, proof = solve(graph, balance)) {
    if (!proof.ok) return null;
    // Lemma 5.3. A route to the first nonnegative position.
    let b = balance.slice(), direct = [];
    for (;;) {
      const i = b.findIndex(v=>v<0);
      if (i<0) break;
      direct.push([i,1]);
      b=move(graph,b,i,1);
    }
    let alternative=[], state=balance.slice();
    for (const action of proof.moves) {
      if (state.every(v=>v>=0)) break;
      state=move(graph,state,...action);
      alternative.push(action);
    }
    return direct.length <= alternative.length ? direct : alternative;
  }

  function* layouts(n, k, prefix=[]) {
    if (n===1) {yield [...prefix,k]; return;}
    for (let i=0;i<=k;i++) yield* layouts(n-1,k-i,[...prefix,i]);
  }
  function coverage(graph, balance, k) {
    return [...layouts(graph.length,k)].map(take => {
      const start=balance.map((v,i)=>v-take[i]);
      const proof=solve(graph,start);
      return {take,start,proof,route:route(graph,start,proof)};
    });
  }
  function rank(graph, balance) {
    for (let k=0; k<=Math.max(0,total(balance))+1; k++)
      if (coverage(graph,balance,k).some(row=>!row.proof.ok)) return k-1;
  }
  function adjacency(n,edges) {
    const g=Array.from({length:n},()=>[]);
    for (const [i,j] of edges) {g[i].push(j); g[j].push(i);}
    return g;
  }
  return {move,solve,route,shortestRoute,layouts,coverage,rank,adjacency,total};
})();
if (typeof module !== "undefined") module.exports = DistrictMath;
