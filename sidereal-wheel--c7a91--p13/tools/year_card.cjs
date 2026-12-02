// Decode the literal month times on the generated paper mask. Use a separately
// implemented reading of the printed rule and compare against the USNO formula.
const assert = require('node:assert/strict');
const sky=require('../sky.js');
require('../chart.js');
const rows=[];
for(const site of [[1900,-90,-180],[2000,45,0],[2024,-33.45,-70.67],[2025,35.68,139.69],[2099,90,180]]){
 const [year,lat,lon]=site, start=Date.UTC(year,0,1), end=Date.UTC(year+1,0,1), ms=Date.UTC(year,5,1);
 const state={lat,lon,ms,lst:sky.sidereal(ms,lon),stars:[],target:''};
 const mask=Chart.plateSVG(state,true);
 const stamps=[...mask.matchAll(/>(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)   (\d\d):(\d\d)<\/text>/g)];
 assert.equal(stamps.length,12);
 let samples=0, maxErrorSeconds=0,worst=null;
 for(let day=start;day<end;day+=86400000)for(const seconds of [0,1799,1800,14400,32399,43200,68350,86399]){
   const date=new Date(day), stamp=stamps[date.getUTCMonth()];
   const read=Number(stamp[2])*3600+Number(stamp[3])*60+(date.getUTCDate()-1)*236+seconds+10*Math.floor(seconds/3600+.5);
   const days=day/86400000-10957.5, hours=seconds/3600, t=(days+hours/24)/36525;
   const usno=6.697375+.065707485828*days+1.0027379*hours+.0854103*t+.0000258*t*t+lon/15;
   const diff=Math.abs(sky.angleHours(read/3600-usno)*3600);
   const screen=sky.paperSetting(day+seconds*1000,sky.paperYear(year,lon));
   assert.equal(screen.seconds,((read%86400)+86400)%86400);
   samples++;
   if(diff>maxErrorSeconds){maxErrorSeconds=diff;worst=new Date(day+seconds*1000).toISOString();}
 }
 assert.ok(maxErrorSeconds<60,JSON.stringify({site,worst,maxErrorSeconds}));
 rows.push({year,lat,lon,totalDays:(end-start)/86400000,samples,maxErrorSeconds,worst});
}
console.log(JSON.stringify({reference:'USNO mean sidereal time, TT=UT1=UTC approximation',test:'parse literal printed monthly stamps and apply the printed arithmetic',rows},null,2));
