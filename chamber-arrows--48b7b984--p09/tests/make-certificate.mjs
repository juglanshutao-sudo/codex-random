import {writeFileSync} from 'node:fs';
import {tables} from '../tables.mjs';
import {notation} from '../engine.mjs';
import {certificate} from '../study.mjs';
const records={};
for (const [id, table] of Object.entries(tables).filter(([,s])=>s.study)) {
  const result=certificate(table.board,'W');
  records[id]=result;
  console.log(id,'win',result.win,'plies',result.plies,'states',result.examined,
    'proof nodes',Object.keys(result.nodes).length,'line',result.line.map(m=>notation(m,4)).join(' '));
}
writeFileSync(new URL('../examples/certificates.json',import.meta.url),JSON.stringify(records,null,2)+'\n');
