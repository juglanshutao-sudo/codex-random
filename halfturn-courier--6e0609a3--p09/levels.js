(function (root) {
  const p=(x,y,face,dir)=>({x,y,face,dir});
  const levels=[
    {name:'接缝来信', district:'海角站', code:'CAPE', map:['......','.##.##','......'],start:p(4,0,0,0),
      stamps:[p(0,2,1)],goal:p(2,2),gates:[],tip:'一直向前越过右端。上排的信使会从左端下排出现，翻到反面后即可盖章。'},
    {name:'逆手巷', district:'旧巷站', code:'ALLEY', map:['..#...','......','.##...'],start:p(0,0,0,2),
      stamps:[p(4,1,1)],goal:p(3,2),gates:[p(4,2,1,2)],tip:'向西过缝。反面时，按「左转」会在图上顺时针转；留意信使肩侧的短翼。'},
    {name:'双面回执',district:'回潮站',code:'TIDE',map:['...#..','.#....','....#.'],start:p(1,0,0,2),
      stamps:[p(4,1,1),p(2,2,0)],goal:p(3,2),gates:[p(5,1,1,3),p(2,1,0,1)],tip:'先去回潮站背面取第一枚章，再穿一次接缝，把正面朝上的回执送回来。'},
    {name:'单向渡口',district:'渡口站',code:'FERRY',map:['......','.#..#.','......','#...#.'],start:p(3,0,0,0),
      stamps:[p(1,3,1,2),p(3,0,0,0)],goal:p(3,2),gates:[p(2,3,1,2),p(3,1,0,1)],tip:'带箭头的印台只认抵达方向。要盖向西章，先绕到印台东侧，再向西进入。'},
    {name:'两圈归航',district:'群岛总站',code:'ISLES',map:['...#...','.#...#.','...#...','.#.....'],start:p(2,1,0,3),
      stamps:[p(0,3,1),p(4,0,0,2),p(5,3,1,1)],goal:p(3,3),gates:[p(6,2,1,3),p(4,1,0,3),p(4,3,1,2)],tip:'跟随三枚邮戳的次序。留意最外两排互换、两条内排也互换，给回程预留通道。'}
  ];
  if (typeof module === 'object' && module.exports) module.exports=levels;
  else root.CourierLevels=levels;
})(globalThis);
