(function (root) {
  const chambers = [
    { name:'The Receiving Hall', note:'Push the amber east onto its seal. The bloom moves after every third step.', period:3, limit:14,
      map:['#########','#*..#...#','#...#...#','#....$.o#','#.......#','##@...###','#########'] },
    { name:'The Dogleg', note:'Approach the sample from two sides. Plan the turn before the bloom closes in.', period:3, limit:18,
      map:['#########','#*..#..o#','#..#....#','#...$...#','#.@.....#','#...#...#','#########'] },
    { name:'Twin Deposits', note:'Each brass seal accepts one sample. Used seals remain safe to walk across.', period:4, limit:24,
      map:['#########','#*#....o#','#.....$.#','#...#...#','#.@..$.o#','#.......#','#########'] },
    { name:'The Narrow Gauge', note:'The shelves divide the floor. Choose which sample you move first.', period:4, limit:32,
      map:['#########','#*...#..#','#..#...o#','#..$....#','#..#.o..#','#.@..$..#','#.......#','#########'] },
    { name:'Last Light', note:'Two bloom sources share this chamber. Keep each sample ahead of both fronts.', period:4, limit:32,
      map:['#########','#*...#.*#','#..$....#','#.o.....#','#...#...#','#...$..o#','#..@....#','#########'] }
  ];
  if (typeof module !== 'undefined' && module.exports) module.exports = chambers;
  else root.VaultChambers = chambers;
})(globalThis);
