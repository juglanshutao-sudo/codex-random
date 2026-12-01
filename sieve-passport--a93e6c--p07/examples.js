const SAMPLES = [
  {name:"CIVL 1101 · §2.8", initial_g:617, tolerance_pct:0.5, pan_g:24, target_pct:50, sieves:[
    [4.75,28],[2,42],[0.85,48],[0.425,128],[0.25,221],[0.15,86],[0.075,40]
  ].map(([mm,retained_g])=>({mm,retained_g}))},
  {name:"CIVL 1101 · 表 2", initial_g:450, tolerance_pct:0.5, pan_g:278.99, target_pct:50, sieves:[
    [2,0],[1.18,9.90],[0.6,24.66],[0.425,17.60],[0.25,23.90],[0.15,35.10],[0.075,59.85]
  ].map(([mm,retained_g])=>({mm,retained_g}))},
  {name:"平段与量程 · 构造对照", initial_g:100, tolerance_pct:0.5, pan_g:20,target_pct:50, sieves:[
    [4,20],[2,30],[1,0],[0.5,30]
  ].map(([mm,retained_g])=>({mm,retained_g}))},
];
if (typeof module !== "undefined" && module.exports) module.exports = SAMPLES;
