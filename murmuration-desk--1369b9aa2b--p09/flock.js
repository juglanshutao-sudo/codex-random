/* The model uses integer flight heights, 0 (sky) to 12 (waterline).
   Active birds sample the same old flock before any of them advance. */
(function (host) {
  'use strict';
  const lines = [null, 2, 6, 10];
  const levels = [
    {name:'青芦湾', en:'REED INLET', place:'江口湿地', time:'16:48', birds:[3,4,5,5,6,7,7,8],
     winds:[0,-1,0,1,-1], flags:3, goal:6, gates:[{at:5,min:7,max:10}],
     arrival:'岸边测水的老龚收起竹尺，留出一段无人踩过的芦苇。', close:'第一根芦梢弯下去。巡河人把小船划得更轻了。'},
    {name:'红砖水塔', en:'WATER TOWER', place:'旧厂区', time:'17:05', birds:[3,4,5,5,6,8,9,10],
     winds:[1,0,-1,-1,1,0], flags:3, goal:7, gates:[{at:3,min:1,max:3},{at:6,min:7,max:9}],
     arrival:'工厂的汽笛早已拆走。两处旧梁，一高一低，还为过冬的鸟留着。', close:'楼顶水箱凉了。维修工在旧班表上记下今年第一群来客。'},
    {name:'灯船外港', en:'LIGHTSHIP REACH', place:'防波堤', time:'17:22', birds:[2,3,4,5,6,7,8,9,10],
     winds:[-1,1,1,-1,0,-1,1], flags:4, goal:8, gates:[{at:4,min:8,max:10},{at:7,min:3,max:5}],
     arrival:'最后一盏航灯亮起来。先到的鸟占低索，余下的要赶在暗潮前落上高桁。', close:'灯船摇过半个刻度。值夜簿里，风向下面多了一行小小的爪印。'}
  ];
  function begin(level) {
    return {turn:0, flags:level.flags, birds:level.birds.map((y,i)=>({y,dy:0,roost:0,id:i}))};
  }
  function choices(s) { return s.flags ? [0,1,2,3] : [0]; }
  function count(s) { return s.birds.filter(b=>b.roost).length; }
  function flight(level,state,action) {
    if(state.turn>=level.winds.length || !choices(state).includes(action)) throw Error('这一步不能出旗');
    const wind=level.winds[state.turn], perch=lines[action], turn=state.turn+1;
    const gate=level.gates.find(g=>g.at===turn);
    const birds=state.birds.map(b=>{
      if(b.roost) return {...b};
      let attract=0, align=0, neighbors=0, crowded=0;
      for(const n of state.birds) {
        if(n===b || n.roost || Math.abs(n.y-b.y)>3) continue;
        attract+=n.y-b.y; align+=n.dy; neighbors++;
        if(n.y===b.y) crowded+=n.id<b.id ? 1 : -1;
      }
      let force=wind*1.15 + b.dy*0.28 + Math.sign(crowded)*0.9;
      if(neighbors) force+=(attract*0.42+align*0.32)/neighbors;
      if(perch!==null && Math.abs(perch-b.y)<=7) force+=Math.sign(perch-b.y)*2.6;
      const dy=Math.min(2,Math.max(-2,Math.round(Math.abs(force))*Math.sign(force)));
      const y=Math.min(12,Math.max(0,b.y+dy));
      return {id:b.id, y, dy:y-b.y, roost:gate && y>=gate.min && y<=gate.max ? turn : 0};
    });
    return {turn, flags:state.flags-(action?1:0), birds};
  }
  function run(level,actions) { return actions.reduce((s,a)=>flight(level,s,a),begin(level)); }
  const api={levels, lines, begin, flight, run, choices, count};
  if(typeof module!=='undefined' && module.exports) module.exports=api; else host.Flock=api;
})(globalThis);
