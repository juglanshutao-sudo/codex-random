const studies = [
  {
    "id": "forcing",
    "title": "先手之隙",
    "goal": "黑方有六个落点。找出唯一能保证获胜的一手。",
    "base": [
      "D4",
      "A4",
      "A5",
      "D2",
      "C3",
      "B5",
      "B3",
      "E2",
      "E1",
      "C5",
      "B2",
      "A3",
      "C1"
    ]
  },
  {
    "id": "twin",
    "title": "一子之差",
    "goal": "将上题最后一枚白子从 C1 移至 E3。原来的胜着还成立吗？",
    "base": [
      "D4",
      "A4",
      "A5",
      "D2",
      "C3",
      "B5",
      "B3",
      "E2",
      "E1",
      "C5",
      "B2",
      "A3",
      "E3"
    ]
  },
  {
    "id": "draw",
    "title": "守住平局",
    "goal": "黑方已无法取胜。六个落点中，只有一处能守到满盘。",
    "base": [
      "D1",
      "E1",
      "C4",
      "C5",
      "E2",
      "A5",
      "A4",
      "C2",
      "E3",
      "D3",
      "B2",
      "C1",
      "B3"
    ]
  },
  {
    "id": "cross",
    "title": "交线裁决",
    "goal": "白方有两个立即取胜的落点。找出同手形成三连与四连的那一个。",
    "base": [
      "D1",
      "A4",
      "C4",
      "B4",
      "C3",
      "E1",
      "B3",
      "A5",
      "E3",
      "D2",
      "C1",
      "E2",
      "B2",
      "B5"
    ]
  }
];
if(typeof module!=="undefined") module.exports=studies;
