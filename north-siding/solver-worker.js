'use strict';

importScripts('engine.js');

self.addEventListener('message', ({ data }) => {
  const { id, state, order } = data;
  self.postMessage({ id, moves: self.YardEngine.solve(state, order) });
});
