// Pure column arithmetic. A puzzle has two addends, a sum, and a radix.
(() => {
  const letters = p => [...new Set((p.a + p.b + p.sum).split(''))];
  const leaders = p => new Set([p.a,p.b,p.sum].filter(s => s.length > 1).map(s => s[0]));
  function columns(p) {
    const width = Math.max(p.a.length,p.b.length,p.sum.length);
    return Array.from({length:width}, (_,i) =>
      [p.a.at(-1-i),p.b.at(-1-i),p.sum.at(-1-i)]);
  }
  function validEntry(p, map, letter, digit) {
    if (!letters(p).includes(letter) || !Number.isInteger(digit) || digit < 0 || digit >= p.base)
      return 'That digit is outside this chamber’s base.';
    if (digit === 0 && leaders(p).has(letter)) return letter + ' begins a word and cannot be zero.';
    for (const [owner, value] of Object.entries(map)) {
      if (owner !== letter && value === digit) return digit + ' already belongs to ' + owner + '.';
    }
    return '';
  }
  function solve(p, fixed = {}, limit = Infinity) {
    if (!Number.isInteger(p.base) || p.base < 2 || p.base > 10 ||
        ![p.a,p.b,p.sum].every(word => /^[A-Z]+$/.test(word)) || letters(p).length > p.base) return [];
    const map = {}, used = new Set(), leading = leaders(p);
    for (const [symbol,digit] of Object.entries(fixed)) {
      if (validEntry(p,map,symbol,digit)) return [];
      map[symbol] = digit;
      used.add(digit);
    }
    const cols = columns(p), results = [];
    function bind(symbol, digit, go) {
      if (!symbol || map[symbol] !== undefined) {
        if ((symbol ? map[symbol] : 0) === digit) go();
        return;
      }
      if (used.has(digit) || (digit === 0 && leading.has(symbol))) return;
      map[symbol] = digit; used.add(digit);
      go();
      used.delete(digit); delete map[symbol];
    }
    function visit(i, carry) {
      if (results.length >= limit) return;
      if (i === cols.length) {
        if (!carry) results.push({...map});
        return;
      }
      const [x,y,z] = cols[i];
      function choose(symbol, go) {
        if (!symbol || map[symbol] !== undefined) { go(symbol ? map[symbol] : 0); return; }
        for (let d=0; d<p.base && results.length<limit; d++) bind(symbol,d,() => go(d));
      }
      choose(x, a => choose(y, b => {
        const total = a+b+carry;
        bind(z,total%p.base,() => visit(i+1,Math.floor(total/p.base)));
      }));
    }
    visit(0,0);
    return results;
  }
  function audit(p, map) {
    let carry = 0;
    return columns(p).map(([a,b,z]) => {
      const val = ch => ch ? map[ch] : 0;
      const incoming = carry;
      const total = [val(a),val(b),incoming].every(Number.isInteger) ? val(a)+val(b)+incoming : null;
      carry = total === null ? null : Math.floor(total/p.base);
      const result = val(z);
      const status = total === null || result === undefined ? 'open' : total%p.base === result ? 'balanced' : 'conflict';
      return {incoming,outgoing:carry,total,result,status};
    });
  }
  function isSolved(p,map) {
    return letters(p).every(k => validEntry(p,map,k,map[k]) === '') &&
      audit(p,map).every((col,i,all) => col.status === 'balanced' && (i < all.length-1 || col.outgoing === 0));
  }
  const api = {letters,leaders,columns,validEntry,solve,audit,isSolved};
  if (typeof module !== 'undefined') module.exports = api;
  else window.PalaceEngine = api;
})();
