const Chapters = [
  {
    "title": "收紧出口",
    "en": "Mobility",
    "note": "把对手的下一个落点压缩到一处。",
    "lesson": "A1 虽能翻八枚，仍给黑棋两手选择。B8 只翻一枚，黑棋只剩一手。",
    "seed": 21,
    "side": "W",
    "board": ".BBBWWWWBBBWWWW.BWWWBBWWBWWWWBBBBWWWBWBBWWBBWBBBWBWWWB..B.BBBBBB",
    "path": "D3 C3 B3 E3 F5 A3 C2 F6 F3 C5 B5 C1 B1 B6 F7 F2 B7 G5 H5 D2 D1 F4 G2 A7 G3 D6 B4 C7 A4 B2 A5 H3 G4 H1 G1 F1 D7 C6 C8 E7 E6 D8 E2 G6 A8 C4 H4 E1 H6 G8 A2 A6 F8 E8 H8",
    "sample": [
      {
        "a": "B8",
        "v": 14,
        "f": 1,
        "m": 1,
        "d": 1
      },
      {
        "a": "G7",
        "v": 2,
        "f": 6,
        "m": 3,
        "d": 3
      },
      {
        "a": "H7",
        "v": 2,
        "f": 4,
        "m": 3,
        "d": 2
      },
      {
        "a": "A1",
        "v": -4,
        "f": 8,
        "m": 2,
        "d": 3
      }
    ]
  },
  {
    "title": "沿边借步",
    "en": "Tempo",
    "note": "试着用边线上的一步换来后手。",
    "lesson": "C1 同时翻两线，只给白棋一个应手。A6 眼前三线得子，但白棋有两个出口。",
    "seed": 32,
    "side": "B",
    "board": "BW.WWWW.BBBWWWWBBWWBWWWBBWBWWBWBBWWWBBW..WWWBWW.WWWWWWWW.BBWWWWB",
    "path": "D3 C3 F5 F6 E6 F4 B3 E7 F7 C5 C4 D6 G7 E3 G4 G3 G6 H7 H8 A2 C6 B5 E8 G5 H4 H3 F2 C2 H2 F8 B2 G8 A3 C7 D7 G1 A1 A4 B7 F3 A5 A7 B4 B6 D2 B1 B8 D1 C8 D8 F1 G2 E2 E1",
    "sample": [
      {
        "a": "C1",
        "v": 20,
        "f": 3,
        "m": 1,
        "d": 2
      },
      {
        "a": "A6",
        "v": 12,
        "f": 5,
        "m": 2,
        "d": 3
      },
      {
        "a": "H6",
        "v": -18,
        "f": 4,
        "m": 3,
        "d": 3
      },
      {
        "a": "H5",
        "v": -26,
        "f": 1,
        "m": 3,
        "d": 1
      }
    ]
  },
  {
    "title": "折回内圈",
    "en": "The pivot",
    "note": "在外沿与内圈之间，找出值得保留的入口。",
    "lesson": "C3 只翻一枚，却保住 +8。H2 翻六枚，给黑棋六个应手，最终落到 −17。",
    "seed": 35,
    "side": "W",
    "board": ".WBB.W..BWBBBBB.BW.WWBBBBWBWBWB.BWWBWWWWBWBWWBWWBBWBWWBWBWWWWWWW",
    "path": "D3 E3 F5 E6 D7 G6 F4 G5 F3 C4 F6 D6 F7 E2 H7 D8 D1 G7 C7 B7 H6 F1 G8 E7 D2 H5 F8 G3 B5 A6 A7 C5 C2 C6 A5 E8 B4 H8 H3 G4 C8 B2 C1 A3 A2 B1 B6 B3 A4 B8 A8 F2 G2",
    "sample": [
      {
        "a": "C3",
        "v": 8,
        "f": 1,
        "m": 2,
        "d": 1
      },
      {
        "a": "H4",
        "v": 2,
        "f": 1,
        "m": 2,
        "d": 1
      },
      {
        "a": "E1",
        "v": -10,
        "f": 3,
        "m": 2,
        "d": 2
      },
      {
        "a": "G1",
        "v": -14,
        "f": 4,
        "m": 5,
        "d": 2
      },
      {
        "a": "H2",
        "v": -17,
        "f": 6,
        "m": 6,
        "d": 2
      }
    ]
  }
];
if (typeof module !== 'undefined') module.exports = Chapters;
