const target=(x,y,bank=0)=>({x,y,r:17,bank});
const circle=(x,y,r)=>({x,y,r});
const bar=(x,y,u,v,r)=>({a:{x,y},b:{x:u,y:v},r});
export const levels=[
  {name:'开球线',en:'Opening Line',note:'按编号穿过两枚圆靶。瞄准时，虚线指向白球的出发方向。',strokes:3,par:1,start:{x:116,y:290},angle:18,power:53,
   targets:[target(335,219),target(610,130)],posts:[circle(472,291,26)],holes:[circle(640,324,18)]},
  {name:'上库折返',en:'Upper Bank',note:'瞄向上方库边。带菱形的 2 号靶要求本杆先碰一次外框。',strokes:3,par:1,start:{x:135,y:280},angle:26,power:58,
   targets:[target(329,138),target(687,143,1)],posts:[circle(531,204,29)],bars:[bar(360,286,492,286,7)],holes:[circle(635,324,19)]},
  {name:'短停转角',en:'Dogleg Stop',note:'第一杆控制停球位置，第二杆换一个方向。同一局内，已经点亮的靶会保留。',strokes:3,par:2,start:{x:110,y:125},angle:352,power:43,
   targets:[target(350,125),target(440,245),target(343,368)],posts:[circle(244,261,30)],bars:[bar(550,202,690,202,8)],holes:[circle(656,125,18)]},
  {name:'双库长廊',en:'Long Corridor',note:'1 号靶需要先碰库。利用两条边的反射，在狭长的安全带内依次穿过三枚靶。',strokes:2,par:1,start:{x:220,y:290},angle:150,power:62,
   targets:[target(126,172,1),target(365,85),target(645,38)],bars:[bar(270,195,548,120,9)],posts:[circle(576,258,23)],holes:[circle(181,106,18),circle(413,312,22)]},
  {name:'斜切终局',en:'Final Cut',note:'斜挡板会改变白球的方向。用它绕过直线路径，再收下最右侧的 3 号靶。',strokes:3,par:2,start:{x:125,y:170},angle:8,power:45,
   targets:[target(265,170),target(406,329),target(660,302)],bars:[bar(385,120,475,210,9),bar(489,259,558,259,6)],posts:[circle(203,299,22)],holes:[circle(313,257,16),circle(705,151,21)]}
];
