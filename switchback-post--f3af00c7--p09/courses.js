const courses = [
  {id:'salt',name:'盐湾短线',region:'Salt Inlet',code:'SB–01',level:'入门',note:'沿南岸出发，在盐仓前收住横向速度，向北接上高架。',cols:20,rows:12,start:[2,9],
   roads:[[1,8,11,11],[8,2,11,11],[8,2,19,5]],
   gates:[{axis:0,at:5.5,lo:8,hi:11,dir:1},{axis:1,at:6.5,lo:8,hi:11,dir:-1},{axis:0,at:16.5,lo:2,hi:5,dir:1}]},
  {id:'quarry',name:'采石场折返',region:'Quarry Fold',code:'SB–02',level:'进阶',note:'在东侧装车口掉头。第二段西行走廊很长，西端通向最后一段南坡。',cols:21,rows:14,start:[2,2],
   roads:[[1,1,18,4],[15,1,18,9],[4,6,18,9],[3,6,6,13],[3,10,12,13]],
   gates:[{axis:0,at:10.5,lo:1,hi:4,dir:1},{axis:1,at:5.5,lo:15,hi:18,dir:1},{axis:0,at:9.5,lo:6,hi:9,dir:-1},{axis:0,at:9.5,lo:10,hi:13,dir:1}]},
  {id:'exchange',name:'双环交换站',region:'Twin Exchange',code:'SB–03',level:'挑战',note:'两条环道在中央相通。先取北段邮戳，再折向南段，最后回到中央交换站。',cols:22,rows:14,start:[11,7],
   roads:[[1,1,21,3],[1,6,21,8],[1,11,21,13],[1,1,4,13],[18,1,21,13],[10,1,12,13]],
   gates:[{axis:0,at:6.5,lo:1,hi:3,dir:-1},{axis:1,at:9.5,lo:1,hi:4,dir:1},{axis:0,at:14.5,lo:11,hi:13,dir:1},{axis:0,at:15.5,lo:6,hi:8,dir:-1}]}
];
if(typeof module!=='undefined') module.exports=courses;
