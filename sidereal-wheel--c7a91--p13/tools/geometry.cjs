const assert=require('node:assert/strict'), sky=require('../sky.js');
const results={sidereal:[],horizons:[]};
function near(x,y,tol){assert.ok(Math.abs(x-y)<=tol, x+' vs '+y);}
for(const [date,expected] of [['2000-01-01T12:00:00Z',18+41/60+50.5484/3600],['1987-04-10T00:00:00Z',13+10/60+46.3668/3600]]){
 const actual=sky.sidereal(Date.parse(date),0);near(actual,expected,0.1/3600);
 results.sidereal.push({date,actual,expected,errorSeconds:(actual-expected)*3600});
}
function inside([x,y],points){
 let hit=false;
 for(let i=0,j=points.length-1;i<points.length;j=i++){
   const [a,b]=points[i],[c,d]=points[j];
   if((b>y)!=(d>y) && x<(c-a)*(y-b)/(d-b)+a)hit=!hit;
 }
 return hit;
}
for(const lat of [-90,-80,-45,-35,-5,5,35,45,80,90]){
 const poly=sky.horizon(lat);let tested=0,wrong=0,maxError=0;
 near(sky.altitude(lat,lat,0),90,2e-6);
 near(sky.altitude(lat,0,6),0,1e-8);near(sky.altitude(lat,0,-6),0,1e-8);
 assert.ok(sky.onHorizon(lat,90)[0]<0 && sky.onHorizon(lat,270)[0]>0);
 for(let dec=-89;dec<90;dec+=2)for(let ra=0;ra<24;ra+=0.375){
   const lst=7.15,p=sky.project(lat,dec,lst-ra),alt=sky.altitude(lat,dec,lst-ra);
   if(Math.abs(alt)>0.15){tested++;if(inside(p,poly)!=(alt>0))wrong++;}
   const [x,y]=sky.project(lat,dec,-ra),rot=-Math.sign(lat)*lst*Math.PI/12;
   maxError=Math.max(maxError,Math.hypot(x*Math.cos(rot)-y*Math.sin(rot)-p[0],x*Math.sin(rot)+y*Math.cos(rot)-p[1]));
 }
 assert.equal(wrong,0);near(maxError,0,1e-8);results.horizons.push({lat,tested,wrong,maxRigidRotationError:maxError});
}
console.log(JSON.stringify(results,null,2));
