/* Screen and print share one coordinate system. Distances are in 0.2 mm units. */
(function () {
  "use strict";
  const TAU = Math.PI * 2;
  const paper = {width: 900, height: 550};
  const studies = [
    {id: "relay", title: "Lunar relay", family: "Eccentric orbits", mark: "I",
      colors: ["#f1b467", "#243151", "#ad3829"], inks: ["Midnight", "Cinnabar"],
      settings: {density: 23, angle: -13, phase: 38, travel: 34},
      plates: [[413,280,252,180,-27],[505,266,244,179,-27]]},
    {id: "shoal", title: "Tidal hinge", family: "Folded shells", mark: "II",
      colors: ["#d6e7cb", "#154458", "#48746a"], inks: ["Petrol", "Verdigris"],
      settings: {density: 21, angle: 18, phase: 154, travel: 43},
      plates: [[401,269,244,155,9],[482,269,240,156,2]]},
    {id: "eddy", title: "Soft collision", family: "Lobed fields", mark: "III",
      colors: ["#e5cddb", "#633658", "#354893"], inks: ["Mulberry", "Ultramarine"],
      settings: {density: 20, angle: 27, phase: 243, travel: 37},
      plates: [[400,280,204,177,-16],[488,257,202,177,8]]}
  ];
  const limits = {density: [15, 28], angle: [-40,40], phase:[0,360], travel:[0,65]};
  const get = id => studies.find(s => s.id === id);
  function cycle(value){
    const phase=value%360;
    return phase<0 ? phase+360 : phase;
  }
  function clean(v) {
    const s = v && get(v.study);
    if (!s || !Object.keys(limits).every(k => typeof v[k] === "number" && Number.isFinite(v[k]) && v[k] >= limits[k][0] && v[k] <= limits[k][1])) return null;
    return {study:s.id, density:Math.round(v.density), angle:v.angle, phase:cycle(v.phase), travel:v.travel};
  }
  function initial(study) {return {study:study.id, ...study.settings};}
  function point(id, r, t, a, b) {
    const c = Math.cos(t), s = Math.sin(t);
    if (id === "relay") return [a*r*c + 36*(1-r), b*r*s + 22*r*c*c];
    if (id === "shoal") return [a*r*(c + 0.08*Math.sin(2*t)) - 17*(1-r), b*r*(s + 0.19*Math.cos(2*t-0.5)) + 12*(1-r)];
    const q = 1 + 0.15*Math.cos(3*t + 0.72*r);
    return [a*r*q*c + 12*(1-r), b*r*q*s];
  }
  function paths(recipe, layer) {
    const s = get(recipe.study), [, , a, b] = s.plates[layer];
    const all = [], n = recipe.density;
    for (let i=1; i<=n; i++) {
      const r = (i-0.15)/n;
      // A closed cubic interpolant avoids tessellation corners at high print magnification.
      const count=32, points=[];
      for(let j=0;j<count;j++) points.push(point(s.id,r,TAU*j/count,a,b));
      const xy = p => p.map(v=>v.toFixed(2)).join(" ");
      let d="M"+xy(points[0]);
      for(let j=0;j<count;j++){
        const p0=points[(j+count-1)%count], p1=points[j], p2=points[(j+1)%count], p3=points[(j+2)%count];
        const c1=p1.map((v,k)=>v+(p2[k]-p0[k])/6);
        const c2=p2.map((v,k)=>v-(p3[k]-p1[k])/6);
        d+="C"+xy(c1)+" "+xy(c2)+" "+xy(p2);
      }
      all.push(d+"Z");
    }
    return all.join("");
  }
  function transform(recipe,layer) {
    const s=get(recipe.study), [bx,by,,,baseAngle]=s.plates[layer], p=recipe.phase*Math.PI/180;
    const x=bx+(layer?recipe.travel*Math.sin(p):0);
    const y=by+(layer?0.48*recipe.travel*Math.cos(p):0);
    return 'translate('+x.toFixed(3)+' '+y.toFixed(3)+') rotate('+(baseAngle+(layer?recipe.angle:0))+')';
  }
  function width(recipe){ return (86/recipe.density).toFixed(3); }
  const marks = '<path d="M22 29h14m-7-7v14 M864 29h14m-7-7v14 M22 521h14m-7-7v14 M864 521h14m-7-7v14" fill="none" stroke="#333" stroke-width="1.6"/>';
  function layerTag(recipe,layer,id) {
    const s=get(recipe.study);
    return '<g id="'+id+'" transform="'+transform(recipe,layer)+'"><path d="'+paths(recipe,layer)+'" stroke="'+s.colors[layer+1]+'" stroke-width="'+width(recipe)+'" fill="none"/></g>';
  }
  function separation(recipe,layer) {
    const s=get(recipe.study);
    return '<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="110mm" viewBox="0 0 900 550"><title>'+s.title+' — Plate '+('AB'[layer])+'</title>'+marks+layerTag(recipe,layer,"plate-"+('ab'[layer]))+'</svg>';
  }
  function combined(recipe, small=false) {
    const s=get(recipe.study);
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 550" aria-hidden="true"><rect width="900" height="550" fill="'+s.colors[0]+'"/>'+(small?"":marks)+layerTag(recipe,0,(small?"thumb-a-":"a-")+s.id)+layerTag(recipe,1,(small?"thumb-b-":"b-")+s.id)+'</svg>';
  }
  const api={paper,studies,get,limits,initial,clean,cycle,point,paths,transform,width,marks,layerTag,separation,combined};
  if (typeof module !== "undefined" && module.exports) module.exports=api;
  else window.FolioModel=api;
})();
