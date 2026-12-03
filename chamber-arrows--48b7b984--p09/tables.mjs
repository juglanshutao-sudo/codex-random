import {standard} from './engine.mjs';
export const tables = {
  compact:{name:'速棋 · 6×6', board:['.B..B.','......','......','......','......','.W..W.'].join(''), note:'双方各两后，在紧凑棋盘争夺最后一步。'},
  classic:{name:'经典 · 10×10', board:standard(), note:'1988 年的标准开局，双方各四后，白方先行。'},
  keyhole:{name:'残局 Ⅰ · 锁眼', board:'.B#.#.W##..####.', note:'白先。找出唯一能取胜的完整着法。', study:true},
  divide:{name:'残局 Ⅱ · 分水岭', board:'#....W####B##..#', note:'白先。切开通道，争取最后一个能移动的回合。', study:true},
  dusk:{name:'残局 Ⅲ · 黄昏线', board:'..B###..W.###.##', note:'白先。判断能否获胜，并寻找最长抵抗。', study:true}
};
