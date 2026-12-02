#!/usr/bin/env node
'use strict';
const desk = require('./calendar.js');
const usage = [
  'Paschal Desk · CE years starting January 1',
  'node cli.cjs resolve YEAR RULE FEAST on [--json]',
  'node cli.cjs resolve YEAR RULE FEAST before|after WEEKDAY [--json]',
  'node cli.cjs verify YEAR RULE FEAST RELATION [WEEKDAY] ISO-DATE CIVIL [--json]',
  'node cli.cjs compare YEAR [--json]',
  'RULE: julian (532–4099), gregorian (1583–4099).',
  'FEAST: '+Object.keys(desk.feasts).join(', '),
  'WEEKDAY: '+desk.weekdays.join(', '),
  'CIVIL: julian, gregorian, rome1582, britain1752.'
].join('\n');
function run(argv) {
  if (!argv.length || argv.includes('--help')) return console.log(usage);
  const [mode,...args] = argv;
  const json = args.at(-1)==='--json';
  if (json) args.pop();
  let result;
  if (mode==='compare' && args.length===1) {
    result=desk.compare(args[0]);
  } else if (['resolve','verify'].includes(mode)) {
    const [year,rule,feast,relation] = args;
    const rest=args.slice(4);
    const weekday=relation==='on'?null:rest.shift();
    if (rest.length!==(mode==='verify'?2:0)) throw Error(usage);
    const query={year,rule,feast,relation,weekday,label:rest[0],civil:rest[1]};
    result=mode==='verify'?desk.verify(query):desk.resolve(query);
  } else throw Error(usage);
  if (json) return console.log(JSON.stringify(desk.record(mode,result),null,2));
  if (mode==='compare'){
    console.log('Gregorian table (Gregorian date): '+result.gregorian.gregorian);
    console.log('Julian table (Gregorian date): '+result.julian.gregorian);
    return console.log('Difference (Julian table minus Gregorian table): '+result.difference+' days');
  }
  console.log('Easter ('+result.rule+'): '+result.easter[result.rule]);
  console.log(result.feast+': '+result.feastDay[result.rule]+'; shift '+result.shift+' days');
  console.log('Julian '+result.date.julian+' = Gregorian '+result.date.gregorian+', '+result.date.weekday+' (JDN '+result.date.jdn+')');
  if (mode==='verify') console.log((result.matches?'MATCH':'MISMATCH')+
    ' · observed '+result.observed.weekday+', '+result.fromFeast+' days from feast; '+result.discrepancy+' days from expected');
}
try {run(process.argv.slice(2))} catch(error){console.error(error.message);process.exitCode=2}
