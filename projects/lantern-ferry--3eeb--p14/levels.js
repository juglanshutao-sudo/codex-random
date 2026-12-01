(function(root) {
  
  const names = ['阿芦','鱼伯','织娘','药童','墨客','雨生'];
  const roles = ['引灯人','守灯人','借光客'];
  const colors = ['#d5a252','#829e91','#ae7967','#8b98b5','#a18d76','#869d7d'];
  const person = (i, weight, need, light, until) => ({
    name:names[i], role:roles[light === 0 ? 2 : light > 1 ? 0 : 1],
    weight, need, light, until, color:colors[i]
  });
  const intro = {
    id:'reed', title:'芦汀初渡', stage:'习渡', chapter:1,
    lesson:'先看载重。点选同岸旅客，再把他们送过河。船要接下一批，须有人随船返回。',
    tides:[3, 2, 3], boatLamp:2, deadline:6,
    people:[person(0,1,1,2,9),person(1,2,1,1,9),person(2,1,1,0,9)]
  };
  function random(seed) {
    let s = seed >>> 0;
    return (lo,hi) => {s=(Math.imul(s,1664525)+1013904223)>>>0;return lo+Math.floor((s/4294967296)*(hi-lo+1));};
  }
  function candidate(seed, count, tides, deadline) {
    const pick=random(seed);
    return {tides:tides || [pick(2,4),pick(2,4),pick(3,5)], boatLamp:2, deadline,
      people:Array.from({length:count},(_,i)=>person(i,pick(1,3),pick(1,2),[3,1,0,2,0,3][i],pick(3,deadline+4)))};
  }
  const specs = [
    ['mist','雾港换灯','守光','船灯跟船走。先算离船一岸的灯够不够，再决定谁陪摆渡人回来。',4,[3,2,4],9,13],
    ['moon','回潮候月','候潮','浅潮每隔几响才会退去。候潮也过一响，两岸旅灯会照常燃尽。',4,null,10,30],
    ['shoal','五客过汀','夜航','有些合法航次会让最后一位旅客滞留。留意下一响载重和灯尽的时刻。',5,null,12,279],
    ['last','末更南浦','深渡','把回程、涨潮和熄灯排进同一张潮表，争取天亮前抵达。',6,null,14,193]
  ];
  function levelFrom(spec,i) {
    const [id,title,stage,lesson,count,tides,deadline,seed]=spec;
    return {...candidate(seed,count,tides,deadline),id,title,stage,lesson,chapter:i+2,seed};
  }
  const tierNames=['静水','逆潮','残灯'];
  function challengeLevels(deck) {
    return deck.flatMap((row,tier)=>row.map(([seed,shortest,first,viable],i)=>{
      const card=i+1,stage=tierNames[tier];
      return {...candidate(seed,4+tier,null,9+tier*2), id:'tide-'+(tier+1)+'-'+card,
        title:stage+'第'+String(card).padStart(2,'0')+'签',stage,card,seed,tier,shortest,first,viable,
        lesson:[
          '先估计每次返航之后的岸灯，争取用更少的响次完成。',
          '这一签必须至少候潮一次。有些首步虽安全，却会让后续缺光或误潮。',
          '最多只有两种首步可以按时完成。留意哪些旅客必须互相补光，先给返程留船位。'
        ][tier]};
    }));
  }
  const api = {intro,candidate,specs,levelFrom,tierNames,challengeLevels,levels:()=>[intro,...specs.map(levelFrom)]};
  if(typeof module !== 'undefined') module.exports=api; else root.Routes=api;
})(globalThis);
