/* The sealed document and the currently visible drawing have separate shapes. */
(function (scope) {
  'use strict';
  const WIDTH = 360, HEIGHT = 160;
  const SEAMS = [[145, 215], [124, 236], [116, 198], [162, 244]];
  const COLORS = ['#162f32', '#ac422e', '#26746e'];
  const SIZES = [2, 5, 10];
  const blankPanel = (block = -1) => ({block, seam: 0, strokes: []});
  function fresh() {
    return {format: 'port-of-masks', version: 1, name: 'Harbour visitor', stage: 'draw',
      index: 0, panels: [blankPanel(0), blankPanel(), blankPanel()]};
  }
  const clone = value => JSON.parse(JSON.stringify(value));
  function project(s) {
    if (s.stage !== 'draw') return {stage:s.stage, index:s.index};
    return {stage:'draw', index:s.index, panel:clone(s.panels[s.index]),
      incoming:s.index ? [...SEAMS[s.panels[s.index-1].seam]] : null};
  }
  function seal(s) {
    if (s.stage !== 'draw') return false;
    const panel=s.panels[s.index];
    if (panel.block < 0 && panel.strokes.length === 0) return false;
    s.stage='closed'; return true;
  }
  function open(s) {
    if(s.stage!=='closed') return false;
    if(s.index===2) s.stage='revealed';
    else {s.index++; s.stage='draw';}
    return true;
  }
  const integer = (v,a,b) => Number.isInteger(v) && v>=a && v<=b;
  function restore(text) {
    if(typeof text!=='string' || text.length>3500000) throw Error('The edition exceeds 3.5 MB.');
    let s;
    try{s=JSON.parse(text);}catch{throw Error('The file is not valid JSON.');}
    if (!s || s.format!=='port-of-masks' || s.version!==1 || typeof s.name!=='string' ||
      !s.name.trim() || s.name.length>48 || /[\u0000-\u001f\u007f]/.test(s.name) ||
      !['draw','closed','revealed'].includes(s.stage) || !integer(s.index,0,2) ||
      (s.stage==='revealed' && s.index!==2) || !Array.isArray(s.panels) || s.panels.length!==3)
      throw Error('Unrecognised edition or fold state.');
    const panels=s.panels.map((p,i)=>{
      if (!p || !integer(p.block,-1,2) || !integer(p.seam,0,3) ||
            !Array.isArray(p.strokes) || p.strokes.length>120)
        throw Error('Invalid fold settings.');
      const strokes=p.strokes.map(st=>{
        if(!st || !integer(st.ink,0,2) || !integer(st.width,0,2) || !Array.isArray(st.points) ||
          !st.points.length || st.points.length>800 ||
          !st.points.every(xy=>Array.isArray(xy) && xy.length===2 && integer(xy[0],0,WIDTH) && integer(xy[1],0,HEIGHT)))
          throw Error('A mark contains invalid ink or coordinates.');
        return {ink:st.ink,width:st.width,points:st.points.map(xy=>[...xy])};
      });
      const empty=p.block<0 && !strokes.length;
      if ((i>s.index && (!empty || p.seam!==0)) ||
          ((i<s.index || (i===s.index && s.stage!=='draw')) && empty)) throw Error('Inconsistent folded sequence.');
      return {block:p.block,seam:p.seam,strokes};
    });
    return {format:s.format,version:1,name:s.name.trim(),stage:s.stage,index:s.index,panels};
  }
  const api={WIDTH,HEIGHT,SEAMS,COLORS,SIZES,blankPanel,fresh,clone,project,seal,open,restore};
  if (typeof module==='object' && module.exports) module.exports=api; else scope.PortModel=api;
})(globalThis);
