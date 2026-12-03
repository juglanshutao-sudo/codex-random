const CASES = [
  {
    "name": "First crossing",
    "width": 2,
    "rungs": [
      0
    ],
    "entries": [
      0,
      1
    ],
    "goals": [
      1,
      0
    ],
    "default": [
      1
    ],
    "par": 1
  },
  {
    "name": "Same platform",
    "width": 2,
    "rungs": [
      0,
      0
    ],
    "entries": [
      1,
      0,
      1
    ],
    "goals": [
      1,
      0,
      1
    ],
    "default": [
      0,
      1
    ],
    "par": 2
  },
  {
    "name": "Late connection",
    "width": 3,
    "rungs": [
      0,
      1,
      0
    ],
    "entries": [
      2,
      1,
      0,
      1
    ],
    "goals": [
      0,
      2,
      1,
      1
    ],
    "default": [
      1,
      0,
      1
    ],
    "par": 2
  },
  {
    "name": "Platform echo",
    "width": 3,
    "rungs": [
      1,
      0,
      1,
      0
    ],
    "entries": [
      0,
      0,
      1,
      2
    ],
    "goals": [
      2,
      0,
      0,
      1
    ],
    "default": [
      1,
      0,
      1,
      0
    ],
    "par": 3
  },
  {
    "name": "Paper transfer",
    "width": 4,
    "rungs": [
      0,
      1,
      2,
      1,
      0
    ],
    "entries": [
      0,
      3,
      2,
      1,
      0
    ],
    "goals": [
      3,
      2,
      2,
      0,
      3
    ],
    "default": [
      0,
      1,
      0,
      1,
      0
    ],
    "par": 3
  },
  {
    "name": "Back passage",
    "width": 4,
    "rungs": [
      2,
      1,
      0,
      2,
      1,
      0
    ],
    "entries": [
      3,
      1,
      2,
      0,
      2
    ],
    "goals": [
      1,
      3,
      2,
      2,
      0
    ],
    "default": [
      0,
      1,
      0,
      1,
      0,
      1
    ],
    "par": 4
  },
  {
    "name": "Split signal",
    "width": 4,
    "rungs": [
      1,
      0,
      2,
      1,
      2,
      0,
      1
    ],
    "entries": [
      1,
      0,
      2,
      3,
      0,
      2
    ],
    "goals": [
      2,
      3,
      0,
      1,
      0,
      3
    ],
    "default": [
      1,
      0,
      1,
      0,
      1,
      0,
      1
    ],
    "par": 4
  },
  {
    "name": "Last departure",
    "width": 4,
    "rungs": [
      0,
      2,
      1,
      0,
      1,
      2,
      1,
      0
    ],
    "entries": [
      0,
      3,
      1,
      2,
      0,
      3
    ],
    "goals": [
      3,
      2,
      0,
      0,
      3,
      1
    ],
    "default": [
      1,
      0,
      1,
      0,
      1,
      0,
      1,
      0
    ],
    "par": 5
  }
];
