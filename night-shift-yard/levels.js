(function () {
  "use strict";

  // Each directed edge takes one minute. Branch zero is the initial route.
  const levels = [
    {
      id: 1,
      name: "白榆站",
      subtitle: "让 K31 沿正线到榆城，再把两列后车分别送往北塘和石湾。",
      startMinute: 22 * 60 + 40,
      maxTicks: 10,
      nodes: {
        W: { x: 98, y: 188, label: "西口", next: ["P1"] },
        P1: { x: 240, y: 188, switch: "S1", next: ["P2", "N"] },
        P2: { x: 420, y: 188, switch: "S2", next: ["A", "D"] },
        N: { x: 348, y: 80, next: ["B"] },
        D: { x: 528, y: 296, next: ["C"] },
        A: { x: 650, y: 188, label: "榆城", terminal: "A" },
        B: { x: 650, y: 80, label: "北塘", terminal: "B" },
        C: { x: 650, y: 296, label: "石湾", terminal: "C" }
      },
      trains: [
        { id: "K31", origin: "W", to: "A", at: 0 },
        { id: "F08", origin: "W", to: "B", at: 2 },
        { id: "K72", origin: "W", to: "C", at: 4 }
      ]
    },
    {
      id: 2,
      name: "青蒲渡",
      subtitle: "河堤与渡口同时发车。留出汇合口，让去盐仓的 F17 紧跟渡口来车。",
      startMinute: 23 * 60 + 12,
      maxTicks: 10,
      nodes: {
        N: { x: 98, y: 88, label: "河堤", next: ["P1"] },
        D: { x: 98, y: 288, label: "渡口", next: ["D1"] },
        P1: { x: 232, y: 88, switch: "S1", next: ["A", "J"] },
        D1: { x: 232, y: 288, next: ["J"] },
        J: { x: 332, y: 188, next: ["P2"] },
        P2: { x: 464, y: 188, switch: "S2", next: ["B", "D2"] },
        D2: { x: 564, y: 288, next: ["C"] },
        A: { x: 650, y: 88, label: "云浦", terminal: "A" },
        B: { x: 650, y: 188, label: "桥东", terminal: "B" },
        C: { x: 650, y: 288, label: "盐仓", terminal: "C" }
      },
      trains: [
        { id: "K26", origin: "N", to: "A", at: 0 },
        { id: "L42", origin: "D", to: "B", at: 0 },
        { id: "F17", origin: "N", to: "C", at: 1 },
        { id: "L09", origin: "D", to: "B", at: 3 }
      ]
    },
    {
      id: 3,
      name: "双溪口",
      subtitle: "让首班溪西来车走北侧绕行线，为林场货车腾出汇合口。",
      startMinute: 23 * 60 + 47,
      maxTicks: 12,
      nodes: {
        W: { x: 98, y: 190, label: "溪西", next: ["P1"] },
        D: { x: 98, y: 300, label: "林场", next: ["D1"] },
        P1: { x: 190, y: 190, switch: "S1", next: ["P2", "N1"] },
        N1: { x: 280, y: 100, next: ["N2"] },
        N2: { x: 325, y: 100, next: ["P2"] },
        D1: { x: 305, y: 300, next: ["P2"] },
        P2: { x: 415, y: 190, switch: "S2", next: ["P3", "N3"] },
        N3: { x: 515, y: 90, next: ["A"] },
        P3: { x: 510, y: 190, switch: "S3", next: ["B", "D2"] },
        D2: { x: 616, y: 296, next: ["C"] },
        A: { x: 650, y: 90, label: "上溪", terminal: "A" },
        B: { x: 650, y: 190, label: "双桥", terminal: "B" },
        C: { x: 650, y: 296, label: "杉埠", terminal: "C" }
      },
      trains: [
        { id: "K54", origin: "W", to: "A", at: 0 },
        { id: "F12", origin: "D", to: "C", at: 0 },
        { id: "L07", origin: "W", to: "B", at: 1 },
        { id: "K63", origin: "D", to: "A", at: 3 },
        { id: "F46", origin: "W", to: "C", at: 4 }
      ]
    },
    {
      id: 4,
      name: "三汊河",
      subtitle: "三口同发。末班两车都去汀港，分走中路和南路，让它们错开一分钟进站。",
      startMinute: 24 * 60 + 16,
      maxTicks: 11,
      nodes: {
        N: { x: 98, y: 86, label: "北汊", next: ["P1"] },
        W: { x: 98, y: 190, label: "中汊", next: ["W1"] },
        D: { x: 98, y: 294, label: "南汊", next: ["P2"] },
        P1: { x: 205, y: 86, switch: "S1", next: ["N1", "J"] },
        W1: { x: 205, y: 190, next: ["J"] },
        P2: { x: 205, y: 294, switch: "S2", next: ["P4", "J"] },
        J: { x: 309, y: 190, next: ["P3"] },
        P3: { x: 426, y: 190, switch: "S3", next: ["N1", "E"] },
        P4: { x: 426, y: 294, switch: "S4", next: ["E", "C"] },
        E: { x: 530, y: 190, next: ["B"] },
        N1: { x: 530, y: 86, next: ["A"] },
        A: { x: 650, y: 86, label: "鹤洲", terminal: "A" },
        B: { x: 650, y: 190, label: "汀港", terminal: "B" },
        C: { x: 650, y: 294, label: "芦湾", terminal: "C" }
      },
      trains: [
        { id: "K16", origin: "N", to: "A", at: 0 },
        { id: "F34", origin: "W", to: "B", at: 0 },
        { id: "L81", origin: "D", to: "C", at: 0 },
        { id: "F23", origin: "N", to: "B", at: 1 },
        { id: "K49", origin: "D", to: "A", at: 2 },
        { id: "L58", origin: "W", to: "B", at: 3 },
        { id: "F76", origin: "D", to: "B", at: 3 }
      ]
    },
    {
      id: 5,
      name: "落星场",
      subtitle: "八列车要在天亮前清场。经过中央渡线会多用一分钟，去机务段的车在东口汇合。",
      startMinute: 28 * 60 + 52,
      maxTicks: 10,
      nodes: {
        N: { x: 98, y: 90, label: "北场", next: ["P1"] },
        D: { x: 98, y: 300, label: "南场", next: ["P2"] },
        P1: { x: 202, y: 90, switch: "S1", next: ["P4", "P3"] },
        P2: { x: 202, y: 300, switch: "S2", next: ["P5", "P3"] },
        P3: { x: 307, y: 195, switch: "S3", next: ["P4", "P5"] },
        P4: { x: 412, y: 90, switch: "S4", next: ["A", "J"] },
        P5: { x: 412, y: 300, switch: "S5", next: ["C", "J"] },
        J: { x: 517, y: 195, next: ["B"] },
        A: { x: 650, y: 90, label: "星原", terminal: "A" },
        B: { x: 650, y: 195, label: "机务段", terminal: "B" },
        C: { x: 650, y: 300, label: "长岬", terminal: "C" }
      },
      trains: [
        { id: "K05", origin: "N", to: "C", at: 0 },
        { id: "F38", origin: "D", to: "B", at: 0 },
        { id: "L66", origin: "N", to: "A", at: 1 },
        { id: "K91", origin: "D", to: "A", at: 1 },
        { id: "F52", origin: "N", to: "B", at: 2 },
        { id: "L73", origin: "D", to: "C", at: 2 },
        { id: "F19", origin: "D", to: "B", at: 3 },
        { id: "K84", origin: "N", to: "C", at: 4 }
      ]
    }
  ];

  globalThis.YardLevels = levels;
  if (typeof module !== "undefined" && module.exports) {
    module.exports = levels;
  }
})();
