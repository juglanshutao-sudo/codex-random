importScripts('engine.js');
self.onmessage = ({data}) => {
  self.postMessage(Terrace.choose(data.state, data.history, data.level).move);
};
