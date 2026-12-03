/* Shared millimetre geometry for the editor, print packet and test runner. */
(function (root) {
  const profiles = {
    Bell: [[0,9],[.08,21],[.18,43],[.31,62],[.45,69],[.58,68],[.70,59],[.82,41],[.92,23],[1,8]],
    Spool: [[0,21],[.08,43],[.23,58],[.38,35],[.48,17],[.57,19],[.72,48],[.86,56],[.94,39],[1,20]],
    Bud: [[0,7],[.17,16],[.32,32],[.52,49],[.67,56],[.79,50],[.92,28],[1,9]]
  };
  const palettes = {
    Madder:['#c34f46','#f49874'], Moss:['#647856','#bdc395'],
    Indigo:['#55648a','#afb9dc'], Ochre:['#be803a','#ebc47f']
  };
  const defaults = () => ({schema:1,name:'Madder bell',height:164,layers:32,pitch:15,
    palette:'Madder',angle:360,profile:profiles.Bell.map(p=>p.slice())});
  function validate(d) {
    if (!d || d.schema!==1) throw Error('Choose a Plica design file (schema 1).');
    if (typeof d.name!=='string'||!d.name.trim()||d.name.length>60) throw Error('Use a design name of 1–60 characters.');
    if (!Object.hasOwn(palettes,d.palette)) throw Error('Unknown paper palette.');
    const bounded=(n,a,b)=> Number.isFinite(n)&&n>=a&&n<=b;
    if (!Number.isInteger(d.layers)||d.layers%2||!bounded(d.layers,12,56)) throw Error('Use an even paper count from 12 to 56 for seam closure.');
    if (!bounded(d.height,100,200)||!bounded(d.pitch,10,24)||!bounded(d.angle,30,360)) throw Error('Height, row pitch or opening outside the supported range.');
    if (!Array.isArray(d.profile)||!bounded(d.profile.length,3,32)) throw Error('Use 3–32 profile points.');
    d.profile.forEach((p,i)=>{
      if (!Array.isArray(p)||p.length!==2||!bounded(p[0],0,1)||!bounded(p[1],5,85)||
          (i>0&&p[0]-d.profile[i-1][0]<.0199999)) throw Error('Keep radii within 5–85 mm and leave 2% height between points.');
    });
    if(d.profile[0][0]!==0||d.profile.at(-1)[0]!==1) throw Error('Profile must span the full height.');
    return d;
  }
  function radius(d,y) {
    let t=Math.min(1,Math.max(0,y/d.height));
    const i=d.profile.findIndex(p=>p[0]>=t);
    if (i<=0) return d.profile[0][1];
    const [a,r]=d.profile[i-1],[b,s]=d.profile[i];
    return r+(s-r)*(t-a)/(b-a);
  }
  function rows(d) {
    const items=[];
    for(let y=d.pitch/2;y<=d.height-1;y+=d.pitch){
      const ys=[y-.4,y+.4,...d.profile.map(p=>p[0]*d.height).filter(v=>v>y-.4&&v<y+.4)];
      items.push({y,x1:2,x2:Math.min(...ys.map(v=>radius(d,v)))-1.5,phase:items.length%2?'B':'A'});
    }
    return items;
  }
  function bonds(d){return Array.from({length:d.layers},(_,i)=>({from:i+1,to:(i+1)%d.layers+1,phase:i%2?'B':'A'}));}
  const api={profiles,palettes,defaults,validate,radius,rows,bonds};
  if(typeof module!=='undefined') module.exports=api;
  root.Plica=api;
})(globalThis);
