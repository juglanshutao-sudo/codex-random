/* Receipt facts are independent of later frames, corrections and opener settings. */
(function(root) {
  "use strict";
  const {teams, replay, checkSide} = typeof module === "object" ? require("./scoring.js") : root.Score;
  const sideCopy = record => ({A: [...record.A], B: [...record.B]});
  const sameBags = (a, b) => teams.every(team => a[team].every((bag, i) => bag === b[team][i]));
  function resultSummary(result) {
    return { total: result.total, next: result.next, winner: result.winner, end: result.end };
  }
  function frameSummary(row, index, end) {
    if (!row.active) return {status:"parked"};
    return {status:index + 1 === end ? "final" : "active", opener:row.opener,
      raw:row.raw, award:row.award, total:row.total, next:index + 1 === end ? null : row.next};
  }
  // Build from the eight bags and the set of sealed frames that existed at decision time.
  function decision(game, index, bags) {
    if (!Number.isInteger(index) || index < 0 || index >= game.rounds.length) throw Error("改判编号无效");
    for (const team of teams) checkSide(bags[team]);
    const before = replay(game);
    if (!before.rows[index].active) throw Error("暂停回合无法改判");
    if (sameBags(game.rounds[index],bags)) throw Error("请先修改袋位");
    const rounds = game.rounds.slice();
    rounds[index] = bags;
    const after = replay({...game, rounds});
    const effects = [];
    for (let i = index; i < rounds.length; i++) {
      const from = frameSummary(before.rows[i],i,before.end);
      const to = frameSummary(after.rows[i],i,after.end);
      if (JSON.stringify(from) !== JSON.stringify(to)) effects.push({round:i+1, before:from, after:to});
    }
    return {round:index+1, sealed:rounds.length, first:game.first,
      before:sideCopy(game.rounds[index]), after:sideCopy(bags),
      from:resultSummary(before), to:resultSummary(after), effects};
  }
  function applyDecision(game, receipt) {
    const index = receipt.round - 1;
    const rounds = [...game.rounds];
    rounds[index] = {...sideCopy(receipt.after), edits:(rounds[index].edits || 0)+1};
    return {...game, rounds, audit:[...(game.audit || []), receipt]};
  }
  // JSON object key ordering is immaterial when checking a portable receipt.
  function equal(a,b) {
    if (a === b) return true;
    if (!a || !b || typeof a !== "object" || typeof b !== "object" || Array.isArray(a)!==Array.isArray(b)) return false;
    const keys = Object.keys(a);
    return keys.length === Object.keys(b).length && keys.every(k=>Object.hasOwn(b,k) && equal(a[k],b[k]));
  }
  function validateAudit(game) {
    if (game.audit === undefined) return;
    if (!Array.isArray(game.audit)) throw Error("改判记录格式无效");
    let rounds = game.rounds.slice(), lastSize = rounds.length;
    for (let j=game.audit.length-1; j>=0; j--) {
      const item=game.audit[j];
      const bad = () => { throw Error("第 "+(j+1)+" 笔改判与袋位凭据不符"); };
      if (!item || !Number.isInteger(item.round) || !Number.isInteger(item.sealed) ||
          item.round < 1 || item.sealed < item.round || item.sealed > lastSize || !teams.includes(item.first)) bad();
      const i=item.round-1;
      for (const team of teams) {checkSide(item.before?.[team]); checkSide(item.after?.[team]);}
      if (!(rounds[i].edits>0) || !sameBags(rounds[i],item.after)) bad();
      lastSize=item.sealed;
      rounds.length=lastSize;
      rounds[i]={...sideCopy(item.before), edits:rounds[i].edits-1};
      const actual=decision({...game, rounds, first:item.first},i,item.after);
      if (!equal(actual,item)) bad();
    }
  }
  const api = { decision, applyDecision, validateAudit, sameBags };
  if(typeof module === "object" && module.exports) module.exports=api;
  else root.Audit=api;
})(globalThis);
