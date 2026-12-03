globalThis.trainingOrder = {
  "format": "spoke-passes/1",
  "name": "巡航后轮 · 演练工单",
  "band": 10,
  "targets": {
    "L": null,
    "R": 110
  },
  "tables": [
    {
      "id": "DEMO-01",
      "instrument": "练习张力计 A",
      "material": "圆钢丝",
      "diameter": "2.0 mm",
      "source": "本项目自建演练表，不能用于实体车轮",
      "version": "1.0",
      "points": [
        [
          10,
          40
        ],
        [
          15,
          65
        ],
        [
          20,
          90
        ],
        [
          25,
          115
        ],
        [
          30,
          140
        ]
      ]
    }
  ],
  "passes": [
    {
      "name": "初测",
      "basis": {
        "wheel": "后轮 16H / A",
        "origin": "气嘴后第一孔",
        "view": "传动侧观察",
        "direction": "顺时针",
        "sides": "LRLRLRLRLRLRLRLR"
      },
      "setup": {
        "L": {
          "instrument": "练习张力计 A",
          "material": "圆钢丝",
          "diameter": "2.0 mm",
          "table": "DEMO-01"
        },
        "R": {
          "instrument": "练习张力计 A",
          "material": "圆钢丝",
          "diameter": "2.0 mm",
          "table": "DEMO-01"
        }
      },
      "readings": [
        {
          "pos": 1,
          "raw": 16
        },
        {
          "pos": 2,
          "raw": 24
        },
        {
          "pos": 3,
          "raw": 17
        },
        {
          "pos": 4,
          "raw": 17
        },
        {
          "pos": 5,
          "raw": 16.5
        },
        {
          "pos": 6,
          "raw": 24.5
        },
        {
          "pos": 7,
          "raw": 17
        },
        {
          "pos": 8,
          "raw": 24
        },
        {
          "pos": 9,
          "raw": 16.5
        },
        {
          "pos": 10,
          "raw": 24.5
        },
        {
          "pos": 11,
          "raw": 17
        },
        {
          "pos": 12,
          "raw": 25
        },
        {
          "pos": 13,
          "raw": 16.5
        },
        {
          "pos": 14,
          "raw": 24.5
        },
        {
          "pos": 15,
          "raw": 17
        },
        {
          "pos": 16,
          "raw": 24
        }
      ]
    },
    {
      "name": "调整后",
      "basis": {
        "wheel": "后轮 16H / A",
        "origin": "气嘴后第一孔",
        "view": "传动侧观察",
        "direction": "顺时针",
        "sides": "LRLRLRLRLRLRLRLR"
      },
      "setup": {
        "L": {
          "instrument": "练习张力计 A",
          "material": "圆钢丝",
          "diameter": "2.0 mm",
          "table": "DEMO-01"
        },
        "R": {
          "instrument": "练习张力计 A",
          "material": "圆钢丝",
          "diameter": "2.0 mm",
          "table": "DEMO-01"
        }
      },
      "readings": [
        {
          "pos": 1,
          "raw": 16
        },
        {
          "pos": 2,
          "raw": 24
        },
        {
          "pos": 3,
          "raw": 17
        },
        {
          "pos": 4,
          "raw": 23.75
        },
        {
          "pos": 5,
          "raw": 16.5
        },
        {
          "pos": 6,
          "raw": 24.5
        },
        {
          "pos": 7,
          "raw": 17
        },
        {
          "pos": 8,
          "raw": 24
        },
        {
          "pos": 9,
          "raw": 16.5
        },
        {
          "pos": 10,
          "raw": 24.5
        },
        {
          "pos": 11,
          "raw": 17
        },
        {
          "pos": 12,
          "raw": 25
        },
        {
          "pos": 13,
          "raw": 16.5
        },
        {
          "pos": 14,
          "raw": 24.5
        },
        {
          "pos": 15,
          "raw": 17
        },
        {
          "pos": 16,
          "raw": 24
        }
      ]
    }
  ]
};
