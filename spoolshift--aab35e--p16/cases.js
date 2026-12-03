"use strict";
const SPOOL_CASES = {
  "night-shift": {
    "tapes": [
      "A",
      "B",
      "C"
    ],
    "params": {
      "mount": 3,
      "unload": 2,
      "seek": 1,
      "read": 1,
      "aging": 18
    },
    "name": "夜班档案馆",
    "jobs": [
      {
        "id": "Map",
        "at": 0,
        "tape": "A",
        "pos": 0,
        "size": 4,
        "due": 12
      },
      {
        "id": "Voice",
        "at": 1,
        "tape": "B",
        "pos": 2,
        "size": 3,
        "due": 14
      },
      {
        "id": "Map2",
        "at": 3,
        "tape": "A",
        "pos": 5,
        "size": 2,
        "due": 18
      },
      {
        "id": "Flood",
        "at": 4,
        "tape": "C",
        "pos": 1,
        "size": 3,
        "due": 15
      },
      {
        "id": "Rain",
        "at": 7,
        "tape": "A",
        "pos": 8,
        "size": 1,
        "due": 22
      },
      {
        "id": "Film",
        "at": 10,
        "tape": "B",
        "pos": 6,
        "size": 3,
        "due": 25
      },
      {
        "id": "Aid",
        "at": 12,
        "tape": "C",
        "pos": 5,
        "size": 2,
        "due": 26
      }
    ]
  },
  "burst": {
    "tapes": [
      "A",
      "B",
      "C"
    ],
    "params": {
      "mount": 3,
      "unload": 2,
      "seek": 1,
      "read": 1,
      "aging": 18
    },
    "name": "合卷班次",
    "jobs": [
      {
        "id": "A1",
        "at": 0,
        "tape": "A",
        "pos": 0,
        "size": 3,
        "due": 15
      },
      {
        "id": "B1",
        "at": 0,
        "tape": "B",
        "pos": 0,
        "size": 3,
        "due": 20
      },
      {
        "id": "C1",
        "at": 0,
        "tape": "C",
        "pos": 0,
        "size": 2,
        "due": 45
      },
      {
        "id": "A2",
        "at": 1,
        "tape": "A",
        "pos": 3,
        "size": 3,
        "due": 22
      },
      {
        "id": "B2",
        "at": 1,
        "tape": "B",
        "pos": 3,
        "size": 3,
        "due": 25
      },
      {
        "id": "A3",
        "at": 2,
        "tape": "A",
        "pos": 6,
        "size": 2,
        "due": 25
      },
      {
        "id": "B3",
        "at": 2,
        "tape": "B",
        "pos": 6,
        "size": 2,
        "due": 30
      }
    ]
  },
  "urgent": {
    "tapes": [
      "A",
      "B",
      "C"
    ],
    "params": {
      "mount": 3,
      "unload": 2,
      "seek": 1,
      "read": 1,
      "aging": 18
    },
    "name": "急调一卷",
    "jobs": [
      {
        "id": "Call",
        "at": 0,
        "tape": "C",
        "pos": 0,
        "size": 2,
        "due": 5
      },
      {
        "id": "A1",
        "at": 0,
        "tape": "A",
        "pos": 0,
        "size": 3,
        "due": 35
      },
      {
        "id": "A2",
        "at": 0,
        "tape": "A",
        "pos": 3,
        "size": 3,
        "due": 38
      },
      {
        "id": "B1",
        "at": 0,
        "tape": "B",
        "pos": 0,
        "size": 4,
        "due": 36
      },
      {
        "id": "B2",
        "at": 0,
        "tape": "B",
        "pos": 4,
        "size": 3,
        "due": 39
      }
    ]
  },
  "hold": {
    "name": "架旁多等一拍",
    "tapes": [
      "A",
      "B",
      "C"
    ],
    "params": {
      "mount": 3,
      "unload": 2,
      "seek": 1,
      "read": 1,
      "aging": 12
    },
    "jobs": [
      {
        "id": "J1",
        "at": 0,
        "tape": "B",
        "pos": 2,
        "size": 2,
        "due": 17
      },
      {
        "id": "J2",
        "at": 3,
        "tape": "B",
        "pos": 1,
        "size": 2,
        "due": 20
      },
      {
        "id": "J3",
        "at": 10,
        "tape": "A",
        "pos": 0,
        "size": 3,
        "due": 27
      },
      {
        "id": "J4",
        "at": 1,
        "tape": "C",
        "pos": 3,
        "size": 2,
        "due": 22
      },
      {
        "id": "J5",
        "at": 8,
        "tape": "C",
        "pos": 2,
        "size": 3,
        "due": 21
      },
      {
        "id": "J6",
        "at": 3,
        "tape": "A",
        "pos": 1,
        "size": 1,
        "due": 24
      }
    ]
  }
};
if (typeof module !== "undefined" && module.exports) module.exports = SPOOL_CASES;
