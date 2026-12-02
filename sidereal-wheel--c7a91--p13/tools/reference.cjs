const assert=require('node:assert/strict'), sky=require('../sky.js');
const fixtures=[];
for(const [date,lon] of [['1900-01-01T00:00:00Z',-180],['2000-01-01T12:00:00Z',0],['2026-01-15T12:00:00Z',139.69],['2026-04-15T22:00:00Z',18.42],['2099-12-31T23:59:59Z',180]]){
 const dateObj=new Date(date),jd0=Date.UTC(dateObj.getUTCFullYear(),dateObj.getUTCMonth(),dateObj.getUTCDate())/86400000+2440587.5;
 const hours=dateObj.getUTCHours()+dateObj.getUTCMinutes()/60+dateObj.getUTCSeconds()/3600;
 const dut=jd0-2451545,t=(dut+hours/24)/36525;
 const usno=sky.wrap(6.697375+.065707485828*dut+1.0027379*hours+.0854103*t+.0000258*t*t+lon/15,24);
 const actual=sky.sidereal(+dateObj,lon),diff=sky.angleHours(actual-usno)*3600;
 assert.ok(Math.abs(diff)<.1);fixtures.push({date,lon,usnoHours:usno,implementedHours:actual,differenceSeconds:diff});
}
console.log(JSON.stringify({source:'https://aa.usno.navy.mil/faq/GAST',assumption:'TT = UT1 = input UTC for this comparison',fixtures},null,2));
