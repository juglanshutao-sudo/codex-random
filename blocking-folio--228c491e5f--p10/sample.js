const SAMPLE = {
  "format": "blocking-folio/1",
  "title": "雾港末班船",
  "scenes": [{
    "name": "候船室",
    "width": 12, "depth": 7,
    "actors": [
      {"name":"守灯人","radius":0.35,"marks":[{"t":0,"x":2,"y":2,"cue":"钟声刚响。"},{"t":8,"x":10,"y":5,"cue":"把灯交给我。"}]},
      {"name":"旅客","radius":0.35,"marks":[{"t":0,"x":10,"y":2,"cue":"把行李放下。"},{"t":8,"x":2,"y":5,"cue":"船还没有走。"}]},
      {"name":"报时员","radius":0.3,"marks":[{"t":0,"x":6,"y":0.9,"cue":"第三声汽笛。"}]}
    ],
    "sets":[{"name":"长木凳","x":4.5,"y":5.5,"w":3,"h":0.75},{"name":"票窗","x":0.4,"y":0.4,"w":1.45,"h":0.75}]
  }]
};
