'use strict';
const Rim = (function geometry(){
 const RAD=Math.PI/180;
 const scenes=[
 {id:'rising',name:'涨潮',latin:'Flood',site:'裂岸浅汊',boat:'初张叶帆',color:'#f4ad7b',width:71,seam:10,ink:'#d47d51',
 poolTop:[0,2,1,5,7,5,9,8,5,6,8,5,6,2,0],poolLow:[0,-3,-5,-4,-7,-6,-8,-9,-7,-8,-5,-3,-4,-2,0],
 boatTop:[0,0,-1,0,2,4,7,11,2,2,1,0,0,2,3],boatLow:[0,-3,-5,-6,-7,-7.6,-7.8,-7.5,-7,-6,-5,-4,-2,0,3]},
 {id:'full',name:'满潮',latin:'High',site:'圆礁深潭',boat:'双折叶帆',color:'#e8c677',width:75,seam:17,ink:'#aa8536',
 poolTop:[0,4,5,8,9,7,8,11,10,9,11,8,6,5,1],poolLow:[0,-3,-5,-8,-7,-9,-10,-9,-7,-9,-8,-6,-3,-2,1],
 boatTop:[1,0,1,2,7,10,2,4,8,13,4,2,1,2,4],boatLow:[1,-2,-4,-6,-7,-8,-8,-8,-8,-7,-6,-4,-2,0,4]},
 {id:'ebbing',name:'退潮',latin:'Ebb',site:'细颈潮沟',boat:'低伏卷叶',color:'#a9c4a3',width:73,seam:23,ink:'#78917c',
 poolTop:[0,3,6,5,3,1,3,4,7,8,6,3,5,2,-1],poolLow:[0,-2,-4,-5,-4,-2,-3,-5,-8,-7,-6,-7,-4,-3,-1],
 boatTop:[3,2,1,0,1,3,5,6,4,2,1,2,3,4,5],boatLow:[3,-1,-3,-4,-5,-6,-6,-6,-5,-5,-4,-3,-1,2,5]}
 ];
 const settings={elevation:32,datum:23,distance:650,thickness:0.16,tab:4,paper:[297,210],limit:2};
 function sample(data,u){
 const t=Math.max(0,Math.min(1,u))*(data.length-1), i=Math.floor(t);
 return data[i]+((data[i+1]??data[i])-data[i])*(t-i);
 }
 function target(scene,u,side){
 const field=side==='A'?'pool':'boat';
 return {upper:sample(scene[field+'Top'],u),lower:sample(scene[field+'Low'],u)};
 }
 function mesh(scene){
 const ca=Math.cos(settings.elevation*RAD),sa=Math.sin(settings.elevation*RAD);
 const world=(i,far)=>{
 const u=i/28, A=target(scene,u,'A'),B=target(scene,1-u,'B');
 const a=far?A.upper:A.lower, b=far?B.lower:B.upper;
 return {x:(u-.5)*scene.width,y:(a-b)/(2*sa),z:settings.datum+(a+b)/(2*ca),a,b,u,far};
 };
 const canonical=[...Array.from({length:29},(_,i)=>world(i,true)),...Array.from({length:27},(_,j)=>world(27-j,false))];
 const ring=canonical.map((_,i)=>canonical[(scene.seam+i)%canonical.length]);
 const edges=ring.map((p,i)=>{
 const q=ring[(i+1)%ring.length],dx=q.x-p.x,dy=q.y-p.y;
 return {length:Math.hypot(dx,dy),angle:Math.atan2(dy,dx)};
 });
 const stops=[0];for(const e of edges)stops.push(stops.at(-1)+e.length);
 return {ring,edges,stops,length:stops.at(-1)};
 }
 // Direction from centre toward eye, right and up form an orthonormal frame.
 function project(p,az=0,el=settings.elevation,dist=Infinity){
 const a=az*RAD,e=el*RAD,x=p.x,y=p.y,z=p.z-settings.datum;
 const right=x*Math.cos(a)+y*Math.sin(a);
 const back=-x*Math.sin(a)+y*Math.cos(a);
 const up=z*Math.cos(e)+back*Math.sin(e),depth=-back*Math.cos(e)+z*Math.sin(e);
 const f=Number.isFinite(dist)?dist/(dist-depth):1;
 return {x:right*f,y:up*f,depth};
 }
 function deviation(scene,side,delta,axis='azimuth'){
 const {ring}=mesh(scene),az=side==='A'?0:180;
 // Compare corresponding target vertices in the calibrated image plane (millimetres).
 return Math.max(...ring.map(p=>{
 const nominal={x:side==='A'?p.x:-p.x,y:side==='A'?p.a:p.b};
 const q=project(p,az+(axis==='azimuth'?delta:0),settings.elevation+(axis==='elevation'?delta:0),settings.distance);
 return Math.hypot(q.x-nominal.x,q.y-nominal.y);
 }));
 }
 function scan(scene,side,axis){
 return Array.from({length:25},(_,i)=>({angle:i-12,error:deviation(scene,side,i-12,axis)}));
 }
 return {scenes,settings,target,mesh,project,deviation,scan};
})();
if(typeof module !== 'undefined') module.exports=Rim;
