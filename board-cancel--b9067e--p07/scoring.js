/* Browser + Node entry point. Raw records are the only persisted match facts. */
(function (root) {
  "use strict";
  const teams = ["A", "B"];
  const points = { hole: 3, board: 1, zero: 0 };
  const allowed = value => typeof value === "string" && Object.hasOwn(points, value);
  function checkSide(bags, complete = true) {
    if (!Array.isArray(bags) || bags.length > 4 || (complete && bags.length !== 4)
      || !Array.from(bags).every(allowed)) throw Error("每队需要四个有效袋位");
  }
  function settle(record, opener) {
    if (!teams.includes(opener)) throw Error("开投队无效");
    if (!record || typeof record !== "object") throw Error("回合记录无效");
    const raw = teams.map(team => {
      checkSide(record[team]);
      return record[team].reduce((sum, bag) => sum + points[bag], 0);
    });
    const cancelled = Math.min(...raw);
    const award = raw.map(value => value - cancelled);
    const next = award[0] ? "A" : award[1] ? "B" : opener;
    return { raw, cancelled, award, opener, next };
  }
  function replay(game) {
    if (!game || game.format !== "board-cancel/1" || !teams.includes(game.first)
      || !Array.isArray(game.rounds)) throw Error("无法识别比赛记录");
    let next = game.first, total = [0, 0], winner = null, end = null;
    const rows = game.rounds.map((record, index) => {
      if (record && record.edits !== undefined && (!Number.isSafeInteger(record.edits) || record.edits < 0))
        throw Error("修订次数无效");
      const result = settle(record, next);
      if (winner) return { active: false, raw: result.raw };
      total = total.map((value, team) => value + result.award[team]);
      next = result.next;
      if (Math.max(...total) >= 21) {
        winner = next;
        end = index + 1;
      }
      return { ...result, active: true, total: [...total] };
    });
    return { rows, total, winner, end, next: winner ? null : next };
  }
  function fresh(first = "A") { return { format: "board-cancel/1", first, rounds: [] }; }
  const api = { settle, replay, fresh, checkSide, teams, points };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Score = api;
})(globalThis);
