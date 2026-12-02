/* Nocturne Press. Pure seeded plate geometry; usable from a browser or Node. */
const Press = (() => {
  'use strict';
  const DEFAULT = Object.freeze({version:1, seed:'Moth atlas', field:'drift', density:62, figures:5, ink:'lichen'});
  const FIELDS = ['drift','halo','split'];
  const INKS = {
    lichen:{bg:'#172923', mid:'#75947c', bright:'#d5ee88', star:'#f4f1d9'},
    ember:{bg:'#36201f', mid:'#ae7260', bright:'#ffbc87', star:'#fff1d5'},
    cyan:{bg:'#102737', mid:'#6a9baa', bright:'#ace8e7', star:'#faf3dc'}
  };
  const R = {x:36,y:109,w:1128,h:571};
  const f = n => Number(n.toFixed(2));
  const safe = s => s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  function recipe(raw) {
    if (!raw || raw.version !== 1) throw Error('This recipe needs version 1.');
    if (typeof raw.seed !== 'string' || !raw.seed.trim() || [...raw.seed].length > 48 || /[\u0000-\u001f\u007f\uFFFE\uFFFF\uD800-\uDFFF]/u.test(raw.seed)) throw Error('Use 1–48 printable characters for the seed.');
    if (!FIELDS.includes(raw.field) || !Object.hasOwn(INKS,raw.ink)) throw Error('Unknown field pattern or ink.');
    if (!Number.isInteger(raw.density) || raw.density < 0 || raw.density > 100) throw Error('Density must be a whole number from 0 to 100.');
    if (!Number.isInteger(raw.figures) || raw.figures < 0 || raw.figures > 7) throw Error('Choose between 0 and 7 figures.');
    return {version:1,seed:raw.seed.trim(),field:raw.field,density:raw.density,figures:raw.figures,ink:raw.ink};
  }
  function hash(s) {
    let h = 2166136261;
    for (let i=0;i<s.length;i++) h=Math.imul(h^s.charCodeAt(i),16777619);
    return h>>>0;
  }
  function random(s) {
    let a=hash(s);
    return () => {
      a=(a+0x6d2b79f5)>>>0;
      let t=Math.imul(a^(a>>>15),1|a);
      t=(t+Math.imul(t^(t>>>7),61|t))^t;
      return ((t^(t>>>14))>>>0)/4294967296;
    };
  }
  const groupNames=['Moth','Lantern','Shuttle','Sickle','Bell','Oar','Spindle','Wren','Loom','Cradle','Kite','Cinder','Vane','Reed','Lute','Hook','Spur','Fin'];
  const adjectives=['Quiet','Hollow','Sable','Ivory','Western','Amber','Wandering','Silver','Silent','Hidden','Distant'];
  const nouns=['Meridian','Current','Passage','Reach','Crossing','Sea','Reverie','Basin','Shore','Pass'];
  const forms=[
    [[-68,13],[-37,-28],[-7,-9],[10,32],[36,5],[65,-33]],
    [[-60,15],[-30,-22],[1,-35],[30,-14],[51,17],[14,29]],
    [[-68,-15],[-42,19],[-13,30],[16,-27],[48,-16],[63,9]],
    [[-68,30],[-49,6],[-21,-19],[16,-29],[53,1]],
    [[-64,-6],[-31,23],[-7,0],[20,19],[34,-15],[63,-27]],
    [[-64,2],[-33,-22],[-16,21],[10,29],[40,-9],[66,2]],
    [[-64,-20],[-39,-4],[-19,24],[12,7],[30,-24],[57,-15]]
  ];
  const centers=[[.22,.30],[.52,.56],[.77,.29],[.19,.78],[.79,.76],[.49,.18],[.48,.85]];
  function geometry(raw) {
    const r=recipe(raw), base=r.seed;
    const id=hash(base), rand=random(base+'#figures'), cloud=random(base+'#profile');
    const phase=cloud()*6.28, warp=cloud()*6.28, space=5.4, grid=new Map(), stars=[], groups=[];
    const count=240+8*r.density;
    function place(x,y,radius,light) {
      x=f(x); y=f(y);
      if(x<R.x+5||x>R.x+R.w-5||y<R.y+5||y>R.y+R.h-5)return -1;
      const cx=Math.floor(x/space),cy=Math.floor(y/space);
      for(let i=cx-1;i<=cx+1;i++) for(let j=cy-1;j<=cy+1;j++)
        for(const p of grid.get(i+','+j) || []) if((x-p.x)**2+(y-p.y)**2<space*space)return -1;
      const p={x,y,r:f(radius),light:f(light)}, key=cx+','+cy;
      if(!grid.has(key))grid.set(key,[]);
      grid.get(key).push(p); stars.push(p); return stars.length-1;
    }
    let names=groupNames.slice(), shapes=forms.slice();
    centers.forEach(([cx,cy])=>{
      const name=names.splice(Math.floor(rand()*names.length),1)[0];
      const form=shapes.splice(Math.floor(rand()*shapes.length),1)[0];
      const x=R.x+R.w*(cx+(rand()-.5)*.04), y=R.y+R.h*(cy+(rand()-.5)*.04);
      const angle=rand()*2.6-1.3, scale=.86+rand()*.36, ids=[];
      form.forEach(([dx,dy])=>{
        const px=x+scale*(dx*Math.cos(angle)-dy*Math.sin(angle))+(rand()-.5)*8;
        const py=y+scale*(dx*Math.sin(angle)+dy*Math.cos(angle))+(rand()-.5)*8;
        const n=place(px,py,1.8+rand()*1.4,.9);
        if(n!==-1)ids.push(n);
      });
      groups.push({name,ids});
    });
    function weight(u,v) {
      let distance;
      if(r.field==='drift')distance=Math.abs(v-(.76-.53*u+.105*Math.sin(5.4*u+phase)));
      if(r.field==='halo')distance=Math.abs(Math.hypot((u-.52)*1.45,v-.50)-.36);
      if(r.field==='split')distance=Math.min(Math.abs(u-.29-.09*Math.sin(4*v+phase)),Math.abs(u-.74-.07*Math.cos(6*v+phase)));
      return .105+.895*Math.exp(-((distance/.113)**2));
    }
    const scatter=random(base+'#dust');
    while(stars.length<count){
      const u=scatter(),v=scatter(),gate=scatter(),size=scatter(),luma=scatter();
      if(gate<weight(u,v))place(R.x+R.w*u,R.y+R.h*v,.7+1.8*size**4,.4+.59*luma);
    }
    return {recipe:r,id,stars,groups:groups.slice(0,r.figures),phase,warp,space,
      title:adjectives[id%adjectives.length]+' '+nouns[Math.floor(id/adjectives.length)%nouns.length]};
  }
  return {DEFAULT,INKS,FIELDS,R,f,safe,geometry,recipe};
})();
if(typeof module!=='undefined')module.exports=Press;
