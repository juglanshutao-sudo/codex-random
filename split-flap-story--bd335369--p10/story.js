/* Original fictional line, stations and six physical cassette orders. */
const story = {
  start: "BRIDGE", end: "UPLAND", tickMs: 320, dwell: 7,
  rings: ["AQFMUWVZBDIK", "PVCIMTRAH OJ", "AOIKFHSTRNLE",
          " LAMBJXDOETV", "TUWNQRGCVPHA", "LAPYEHTVFSOD"],
  cues: [
    { word: "I KEPT", gloss: "我留了", note: "广播还在报水位。父亲把打孔钳放下，读到第一个人称。" },
    { word: "A SEAT", gloss: "一个座位", note: "他摸到口袋里的半张票。另一半，在河对岸那个人手里。" },
    { word: "FOR US", gloss: "给我们", note: "六块黑铁皮，替一个从来不开口的人说完了一句话。" }
  ],
  departure: { gloss: "桥头站", note: "水漫过第三根桥墩时，父亲还守着售票窗。对岸的末班车，要换地方停了。" },
  arrival: { gloss: "高地站", note: "父亲拉下售票窗。他没有锁门，只把那半张车票带去了高地。" }
};
if (typeof module !== "undefined") module.exports = story;
