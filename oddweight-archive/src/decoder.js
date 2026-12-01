const Decoder = (() => {
  // The editor indexes rows and pieces from zero. The exported ledger uses one-based numbers.
  function key(word, missing = null) {
    let reading = '';
    for (const [row, value] of word.entries()) {
      if (row !== missing) reading += value > 0 ? '+' : value < 0 ? '-' : '=';
    }
    return reading;
  }

  function label(world) {
    const number = String(world.coin + 1).padStart(2, '0');
    return number + ' 号' + (world.sign === 1 ? '偏重' : '偏轻');
  }

  function build(plan, grid) {
    const complete = Protocol.analyze(grid, -1);
    const rowIndices = grid.map((_, row) => row);
    const dictionary = [];
    for (const missing of [-1, ...rowIndices]) {
      const analysis = missing === -1 ? complete : Protocol.analyze(grid, missing);
      const rows = rowIndices.filter(row => row !== missing).map(row => row + 1);
      for (const group of analysis.groups) {
        dictionary.push({
          missing: missing === -1 ? null : missing + 1,
          rows,
          key: group.key,
          candidates: group.worlds.map(world => ({
            piece: world.coin + 1,
            direction: world.sign === 1 ? 'heavy' : 'light'
          }))
        });
      }
    }

    return {
      format: 'oddweight-protocol-v1',
      title: plan.title,
      placementLegend: {'1': '左盘', '0': '盘外', '-1': '右盘'},
      readingLegend: {'+': '左盘重', '=': '平衡', '-': '右盘重'},
      guide: [
        '一批铸片中恰有一枚偏重或偏轻，其余均等重。placements 每行是一轮称量，每列是一枚铸片，轮次和铸片编号都从 1 开始。',
        '查 dictionary 时先选缺失的轮次 missing，记录完整时选 null。按 rows 列出的轮次，把实际读数依次拼成 key。',
        'candidates 列出与该记录相符的全部假设。piece 是铸片编号，heavy 表示偏重，light 表示偏轻。若没有对应的 key，则这份读数与方案中的所有假设都不相符。',
        'minDistance 是不同假设的完整读数至少有几轮不同。robust 为 true 表示缺失任意一轮后仍可唯一解码。'
      ],
      placements: grid.map(row => [...row]),
      minDistance: complete.minDistance,
      robust: complete.robust,
      dictionary
    };
  }

  function download(plan, grid) {
    const json = JSON.stringify(build(plan, grid), null, 2) + '\n';
    const url = URL.createObjectURL(new Blob([json], {type: 'application/json;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'lacuna-' + plan.id + '.json';
    document.body.append(link);
    try {
      link.click();
    } finally {
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  }

  return {key, label, build, download};
})();
