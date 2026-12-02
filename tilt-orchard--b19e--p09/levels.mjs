import {parse} from './engine.mjs';

const plots = [
  ['Windfall Lane', 'A turn at the boundary lines up both fruits with their baskets.', 4, 2, ['..b...', '...#..', '.#.B#.', 'a.#...', '...A..']],
  ['The Crooked Row', 'A hedge end can turn a long glide into a short one.', 6, 4, ['..#...', '..#.#.', '.B....', 'a#.b#.', '..A#..']],
  ['Hedgerow Gate', 'Stack the two fruits in one lane to give the rear fruit a new stopping point.', 7, 5, ['......', '.#..#.', 'B.##.a', 'A#..#.', '....b.']],
  ['Plum Crossing', 'Three fruit share this plot. Each can pass over another fruit’s basket.', 8, 6, ['.b#.a.', 'Cc..#.', '.#B.A.', '..#...', '....#.']],
  ['Terrace Steps', 'Long open rows connect the two ends of this hillside.', 10, 8, ['.A.#..', 'C#....', 'B.c#.a', '......', '.#..#b', '...#..']],
  ['Switchback Hill', 'A fruit parked between the hedges can line up the next harvest.', 10, 9, ['.C#...', '....b.', 'A#..#.', '..#.c.', '...#.a', '.#.B..']],
  ['The Long Acre', 'A narrow spindle of hedges divides this wide plot into two working lanes.', 12, 11, ['....#..', '.#.....', 'c.B#.#C', '.#..A#b', '...#.a.']],
  ['Last Light', 'The season ends in a tangle of short rows with just one spare tilt.', 14, 13, ['..#...', '....#.', '.#...C', '.b.#.a', 'A#B.#c', '......']]
];
export const levels = plots.map(([name, note, budget, par, rows]) => ({name, note, budget, par, rows, ...parse(rows)}));
