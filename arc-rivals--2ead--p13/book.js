/* Portable match book. Each variation points to an earlier line and shared prefix. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./engine.js'));
  else root.ArcBook = factory(root.ArcGame);
})(globalThis, function (game) {
  'use strict';
  const openings = ['blank', 'gift', 'ending', 'sample', 'branch'];
  function samePrefix(prefix, history) {
    return prefix.every((p, i) => history[i] && p[0] === history[i][0] && p[1] === history[i][1]);
  }
  function checkState(s) {
    if (!s || !openings.includes(s.opening) || !['local','cpu'].includes(s.mode) ||
        ![0,1].includes(s.human) || ![1,2].includes(s.round)) throw Error('无法识别对局设置。');
    const history = game.replay(s.history);
    const prefix = game.replay(s.prefix);
    if (prefix.length >= 4 || !samePrefix(prefix, history)) throw Error('开局与针谱不一致。');
    if (s.round === 2 && (!Number.isInteger(s.previous) || Math.abs(s.previous)>6)) throw Error('换席首局净分无效。');
    return {opening:s.opening, mode:s.mode, human:s.human, round:s.round,
      previous:s.round === 2 ? s.previous : null, prefix, history};
  }
  function start(s) {
    return {format:'arc-rivals',version:2,active:0,lines:[{parent:null,depth:0,state:checkState(s)}]};
  }
  function read(s) {
    if (s && !('format' in s) && s.opening) return start(s); // Early single-game save.
    if (!s || s.format !== 'arc-rivals' || s.version !== 2 || !Array.isArray(s.lines) ||
        s.lines.length === 0 || !Number.isInteger(s.active) || !s.lines[s.active]) throw Error('不是可读取的绣谱册。');
    const lines = [];
    for (const entry of s.lines) {
      if (!entry || !Number.isInteger(entry.depth)) throw Error('分支缺少起点。');
      const {parent, depth} = entry;
      const state = checkState(entry.state);
      if (parent === null) {
        if (depth !== 0) throw Error('原谱起点无效。');
      } else {
        if (!Number.isInteger(parent) || parent < 0 || parent >= lines.length) throw Error('分支来源无效。');
        const source = lines[parent].state.history;
        if (depth < 0 || depth > 3 || depth > source.length || depth > state.history.length ||
            !samePrefix(source.slice(0,depth), state.history)) throw Error('两条线路的起点不同。');
      }
      lines.push({parent,depth,state});
    }
    return {format:'arc-rivals',version:2,active:s.active,lines};
  }
  function add(book, state, parent = null, depth = 0) {
    book.active = book.lines.length;
    book.lines.push({parent, depth, state});
  }
  return {start, read, add};
});
