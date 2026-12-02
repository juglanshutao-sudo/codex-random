const E=require('../engine'),fs=require('node:fs');
const g=E.readRecord(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));
console.log('BRACKEN ESTUARY · '+g.seed);
for(const r of g.log) console.log('W'+r.week+'  '+E.weather[r.sky].name+' | '+E.works[r.action].name+' | harvest '+r.harvest+' | grain '+r.after.grain+' | coin '+r.after.coin+' | soil '+r.after.soil+' | levee '+r.after.levee+(r.ballot!==null?' | votes '+r.ballot+'/3':''));
console.log(g.ending?g.ending.title:'Season in progress');
