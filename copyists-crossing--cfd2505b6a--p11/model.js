const W = {O:'祖', A:'甲', B:'乙', C:'丙', D:'丁'};
const LEAVES = ['上叶','中叶','下叶'];
function readings(c, w) {
  return c.rows[w].split('').map((value, i) => c.sites[i][2].split('|')[Number(value)]);
}
function donors(parentC, parentD) {
  const branches = {A:'A', B:'B', C:parentC};
  return ['A','B','C'].filter(book => branches[book] !== branches[parentD]);
}
function hypotheses() {
  const all = [];
  for (const cp of ['A','B']) for (const dp of ['A','B','C']) {
    all.push({cp,dp,leaf:-1,donor:''});
    for (const donor of donors(cp, dp)) {
      for (let leaf=0;leaf<3;leaf++) all.push({cp,dp,leaf,donor});
    }
  }
  return all;
}
// Which physical exemplar the final copyist used for a particular leaf.
function sourceForLeaf(h, leaf) {
  return h.leaf === leaf ? h.donor : h.dp;
}
function filterByReceipt(models, leaf, source) {
  return models.filter(h => sourceForLeaf(h, leaf) === source);
}
function predict(c,h) {
  const cText = c.rows[h.cp].split('');
  cText[c.hand] = c.rows.C[c.hand];
  const sources = {...c.rows, C:cText.join('')};
  const dText = sources[h.dp].split('');
  if(h.leaf >= 0) {
    const start = 2*h.leaf;
    dText.splice(start,2,...sources[h.donor].slice(start,start+2));
  }
  return {C:cText,D:dText};
}
function clashes(c,h) {
  const expected = predict(c,h);
  const mismatches = [];
  for(const witness of ['C','D']) {
    expected[witness].forEach((value, site) => {
      if (value !== c.rows[witness][site])
        mismatches.push({witness,site,expected:c.sites[site][2].split('|')[Number(value)],seen:readings(c,witness)[site]});
    });
  }
  return mismatches;
}
function solutions(c) { return hypotheses().filter(h => clashes(c,h).length === 0); }
function signature(h) {
  return '丙承'+W[h.cp]+'，丁承'+W[h.dp]+'，'+(h.leaf<0?'全卷直抄':LEAVES[h.leaf]+'借'+W[h.donor]);
}
if (typeof module !== 'undefined') module.exports = {readings,donors,hypotheses,sourceForLeaf,filterByReceipt,predict,clashes,solutions,signature};
