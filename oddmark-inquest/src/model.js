const OddModel = (() => {
  // A column gives the three observations for a heavy die. Its negative
  // gives those for a light die. All 24 signed columns are distinct.
  const trialRows = [
    [-1, -1, -1, -1,  1,  1,  1,  1,  0,  0,  0,  0],
    [-1, -1,  0,  1, -1, -1,  0,  0,  0,  1,  1,  1],
    [ 0,  1, -1,  0, -1,  1, -1,  0,  1, -1,  0,  1]
  ];

  function hypotheses() {
    const all = [];
    for (let seal = 1; seal <= 12; seal++) {
      all.push({ seal, sign: 1 }, { seal, sign: -1 });
    }
    return all;
  }

  function validate(layout) {
    if (!Array.isArray(layout) || layout.length !== 12) return '请为十二枚印章分别指定盘位。';
    let left = 0;
    let right = 0;
    for (const side of layout) {
      if (side === -1) left++;
      else if (side === 1) right++;
      else if (side !== 0) return '盘位须为左盘、右盘或印架。';
    }
    if (!left || !right) return '请在两侧秤盘各放至少一枚印章。';
    if (left !== right) return '请让两侧印章数量相同，再称量。';
    return '';
  }

  function outcome(layout, hypothesis) {
    const side = layout[hypothesis.seal - 1];
    return side === 0 ? 0 : side * hypothesis.sign;
  }

  function remaining(history) {
    return hypotheses().filter(candidate =>
      history.every(trial => outcome(trial.layout, candidate) === trial.outcome)
    );
  }

  function used(row, history) {
    return history.some(({ layout }) =>
      row.every((side, i) => side === layout[i]) ||
      row.every((side, i) => side === -layout[i])
    );
  }

  function recommend(history) {
    const candidates = remaining(history);
    const choices = [];
    for (const row of trialRows) {
      if (used(row, history)) continue;
      const counts = [0, 0, 0];
      for (const candidate of candidates) counts[outcome(row, candidate) + 1]++;
      // With equiprobable candidates, expected survivors equal the sum
      // of squared bucket counts divided by the current candidate count.
      choices.push({
        row,
        worst: Math.max(...counts),
        squaredSum: counts.reduce((sum, count) => sum + count * count, 0),
        level: counts[1]
      });
    }
    choices.sort((a, b) => a.worst - b.worst || a.squaredSum - b.squaredSum || a.level - b.level);
    return choices.length ? choices[0].row.slice() : null;
  }

  return { hypotheses, validate, outcome, remaining, recommend };
})();
