/* Measurements are computed on an integer lattice of 400 ticks per millimetre.
   This represents every hundredth-mm input and its exact quarter repeat. */
"use strict";
const Curtain = (() => {
  const T = 400;
  const mm = x => x / T;
  const mod = (x, r) => ((x % r) + r) % r;
  const modes = ["straight", "half", "quarter", "custom"];
  const base = {
    format: "curtain-match/1", name: "Studio survey", panels: 4, width: 1350,
    height: 2300, heading: 150, hem: 150, repeat: 720, match: "half",
    shift: 0, roll: 12000, initial: 80, anchor: 230, motif: "sprig"
  };
  const examples = {
    studio: {...base},
    wisteria: {...base, name:"Wisteria · long repeat", panels:3, width:1340,
      height:2150, heading:100, hem:200, repeat:1670, roll:9600, initial:280, anchor:410, motif:"sprig"},
    manila: {...base, name:"Manila · quarter drop", width:1390, height:2100,
      heading:120, hem:180, repeat:435, match:"quarter", initial:15, anchor:115, roll:10800, motif:"arc"}
  };
  function dimension(value, name, min = 0, max = 1000000) {
    if (typeof value !== "number" || !Number.isFinite(value) || value < min || value > max ||
        Math.abs(value * 100 - Math.round(value * 100)) > 0.000001)
      throw Error(name + " must be " + min + "–" + max + " mm with at most two decimal places.");
    return Math.round(value * 100) * 4;
  }
  function prepare(job) {
    if (!job || job.format !== base.format) throw Error("Choose a curtain-match/1 job file.");
    if (typeof job.name !== "string" || !job.name.trim() || job.name.length > 100)
      throw Error("Enter a job name of 1–100 characters.");
    if (!Number.isInteger(job.panels) || job.panels < 1 || job.panels > 16)
      throw Error("Set the number of full widths to an integer from 1 to 16.");
    if (!modes.includes(job.match) || !["sprig","arc"].includes(job.motif)) throw Error("Unknown match or proof motif.");
    const r = dimension(job.repeat, "Vertical repeat", 0.01, 10000);
    const width = dimension(job.width, "Stitch-line width", 0.01, 10000);
    const h = dimension(job.height, "Finished drop", 0.01, 30000);
    const a = dimension(job.heading, "Heading turnover", 0, 10000);
    const b = dimension(job.hem, "Bottom turnover", 0, 10000);
    const roll = dimension(job.roll, "Usable roll");
    const initial = dimension(job.initial, "Phase at roll start");
    const anchor = dimension(job.anchor, "Phase at first heading");
    const custom = job.match === "custom" ? dimension(job.shift, "Measured edge offset", -10000, 10000) : 0;
    if (anchor >= r || initial >= r) throw Error("Both phase marks must be smaller than the vertical repeat.");
    if (job.match === "custom" && Math.abs(custom) >= r) throw Error("Measured edge offset must be less than one repeat in magnitude.");
    const shift = {straight:0, half:r/2, quarter:r/4, custom}[job.match];
    const panels = Array.from({length:job.panels}, (_,i) => ({
      id:i+1, target:mod(anchor + i*shift, r), length:a+h+b
    }));
    return {r,width,h,a,b,roll,initial,anchor,shift,panels};
  }
  function solve(job) {
    const {r,width,h,a,b,roll,initial,shift,panels} = prepare(job);
    const n = panels.length;
    const nextStart = (cursor, p) => cursor + mod(p.target - initial - a - cursor, r);
    // Earlier completion of a subset dominates later ones: the first permitted
    // start at/after an earlier cursor can never be later for any next panel.
    const count = 1 << n, end = new Float64Array(count).fill(Infinity);
    const last = new Int8Array(count);
    end[0] = 0;
    for (let mask=0; mask<count-1; mask++) {
      for (let i=0; i<n; i++) {
        if (mask & (1<<i)) continue;
        const to = mask | (1<<i), p = panels[i];
        const finish = nextStart(end[mask], p) + p.length;
        if (finish < end[to]) { end[to] = finish; last[to] = i; }
      }
    }
    const order = [];
    for (let mask=count-1; mask; ) {
      const i = last[mask]; order.unshift(panels[i]); mask ^= 1<<i;
    }
    let cursor = 0;
    const cuts = order.map((p,i) => {
      const start = nextStart(cursor,p), gap = start - cursor;
      cursor = start+p.length;
      const left = mod(initial + start + a,r);
      return {cut:i+1, panel:p.id, start:mm(start), end:mm(cursor), gap:mm(gap),
        fold:mm(start+a), bottomFold:mm(cursor-b), length:mm(p.length),
        rawPhase:mm(mod(initial+start,r)), left:mm(left), right:mm(mod(left+shift,r))};
    });
    const hung = [...cuts].sort((x,y) => x.panel-y.panel);
    const seams = hung.slice(1).map((p,i) => ({
      from:hung[i].panel, to:p.panel, right:hung[i].right, left:p.left,
      difference:mm(mod(Math.round((p.left-hung[i].right)*T), r))
    }));
    const inOrder = panels.reduce((c,p) => nextStart(c,p) + p.length, 0);
    const loss = cuts.reduce((v,p)=>v+Math.round(p.gap*T),0);
    return {unit:"mm", fit:cursor<=roll, used:mm(cursor), gapTotal:mm(loss),
      tail:mm(Math.max(roll-cursor,0)), shortage:mm(Math.max(cursor-roll,0)),
      hangingOrderUsed:mm(inOrder), saved:mm(inOrder-cursor), shift:mm(shift),
      rawLength:mm(a+h+b), flatWidth:mm(width*n), cuts, seams};
  }
  return {solve,prepare,examples,base};
})();
if (typeof module === "object" && module.exports) module.exports = Curtain;
