import fs from 'node:fs';
import {shape,sweep} from './model.mjs';

try {
  const [action='shape', name, family='Diagonal', low='0.5', high='1.7', steps='48'] = process.argv.slice(2);
  if (!['shape','sweep','batch'].includes(action)) throw Error('Actions: shape, sweep, batch');
  const rows = JSON.parse(fs.readFileSync(!name || name === '-' ? 0 : name,'utf8'));
  const result = action === 'batch' ? rows.map(shape) : action === 'sweep' ?
    sweep(rows,family,Number(low),Number(high),Number(steps)) : shape(rows);
  console.log(JSON.stringify(result));
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
