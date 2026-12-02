#!/usr/bin/env node
import { linkSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { decimalInteger, Lexicon } from './metric-lexicon.mjs';

const help = `Metric Lexicon / 近词检索树

  node lexicon.mjs query (--lexicon WORDS.tsv | --index SNAPSHOT.json)
      --word TERM --radius N [--limit N] [--trace]
  node lexicon.mjs batch (--lexicon WORDS.tsv | --index SNAPSHOT.json)
      --queries REQUESTS.jsonl
  node lexicon.mjs build --lexicon WORDS.tsv --output SNAPSHOT.json

Dictionary rows are UTF-8 term<TAB>frequency, with unsigned decimal counts.
Use - for a dictionary or batch request file on stdin. Batch requests have
word and radius fields plus optional limit and trace fields. Results are JSON
or JSON Lines. A display limit includes the full distance-frequency tie.
Build creates a new file. Use --word= for empty and --word=-term for dashes.
`;

const dictionary = { lexicon: { type: 'string' }, index: { type: 'string' } };
const options = {
  query: {
    ...dictionary,
    word: { type: 'string' }, radius: { type: 'string' },
    limit: { type: 'string' }, trace: { type: 'boolean' },
  },
  batch: { ...dictionary, queries: { type: 'string' } },
  build: { lexicon: { type: 'string' }, output: { type: 'string' } },
};

function readText(path, label) {
  const bytes = readFileSync(path === '-' ? 0 : path);
  try {
    return new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes);
  } catch {
    throw new Error(`${label} ${JSON.stringify(path)} must be valid UTF-8`);
  }
}

function parseJson(text, label) {
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`${label} must be valid JSON`);
  }
}

function rejectDuplicateRequestFields(text, label) {
  // JSON.parse validates syntax first. Scan complete string tokens so escaped
  // quotes in values cannot be mistaken for key boundaries.
  const tokens = text.matchAll(/"(?:[^"\\]|\\[\s\S])*"|[{}\[\]:]/gu);
  const seen = new Set();
  let depth = 0;
  let previous;
  for (const [token] of tokens) {
    if (token === '{' || token === '[') depth++;
    else if (token === '}' || token === ']') depth--;
    else if (token === ':' && depth === 1) {
      const key = JSON.parse(previous);
      if (seen.has(key)) throw new Error(`${label} has duplicate field ${JSON.stringify(key)}`);
      seen.add(key);
    }
    previous = token;
  }
}

function loadModel({ lexicon, index }) {
  if ((lexicon === undefined) === (index === undefined)) {
    throw new Error('provide exactly one of --lexicon or --index');
  }
  if (lexicon !== undefined) return Lexicon.fromTsv(readText(lexicon, 'lexicon'));
  const text = readText(index, 'index').replace(/^\ufeff/u, '');
  return Lexicon.fromSnapshot(parseJson(text, 'index'));
}

function saveNewSnapshot(path, snapshot) {
  if (path === '-') throw new Error('--output must be a new snapshot file path');
  const target = resolve(path);
  const temporary = mkdtempSync(join(dirname(target), '.metric-lexicon-'));
  const staged = join(temporary, 'snapshot.json');
  try {
    writeFileSync(staged, `${JSON.stringify(snapshot, null, 2)}\n`, { mode: 0o600 });
    linkSync(staged, target);
  } catch (error) {
    if (error.code === 'EEXIST') throw new Error(`snapshot already exists at ${JSON.stringify(path)}`);
    throw error;
  } finally {
    rmSync(temporary, { recursive: true, force: true });
  }
}

function batchRows(text, model) {
  const rows = text.replace(/^\ufeff/u, '').split(/\r\n|\r|\n/u);
  const results = [];
  for (let i = 0; i < rows.length; i++) {
    if (rows[i].trim() === '') continue;
    const label = `query line ${i + 1}`;
    const request = parseJson(rows[i], label);
    if (!request || typeof request !== 'object' || Array.isArray(request)
        || Object.keys(request).some(key => !['word', 'radius', 'limit', 'trace'].includes(key))) {
      throw new Error(`${label} must be an object with word, radius and optional limit or trace`);
    }
    rejectDuplicateRequestFields(rows[i], label);
    try {
      results.push(JSON.stringify(model.query(request.word, request)));
    } catch (error) {
      throw new Error(`${label}: ${error.message}`);
    }
  }
  return results.length ? `${results.join('\n')}\n` : '';
}

function main([command, ...args]) {
  if (command === undefined || command === '--help' || command === '-h'
      || (args.length === 1 && ['--help', '-h'].includes(args[0]))) {
    process.stdout.write(help);
    return;
  }
  if (!Object.hasOwn(options, command)) throw new Error(`unknown command ${JSON.stringify(command)}`);
  const { values, tokens } = parseArgs({ args, options: options[command], tokens: true });
  const seen = new Set();
  for (const token of tokens) {
    if (token.kind === 'option' && seen.has(token.name)) throw new Error(`duplicate --${token.name}`);
    seen.add(token.name);
  }
  if (command === 'build') {
    if (values.lexicon === undefined || !values.output) throw new Error('build requires --lexicon and --output');
    const model = loadModel(values);
    const snapshot = model.snapshot();
    saveNewSnapshot(values.output, snapshot);
    process.stdout.write(`${JSON.stringify({ snapshot: values.output, uniqueTerms: model.size, policy: snapshot.policy }, null, 2)}\n`);
  } else if (command === 'query') {
    if (values.word === undefined) throw new Error('query requires --word');
    const radius = decimalInteger(values.radius, 'radius');
    const limit = values.limit === undefined ? undefined : decimalInteger(values.limit, 'limit', 1);
    const model = loadModel(values);
    const result = model.query(values.word, { radius, limit, trace: values.trace });
    process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
  } else {
    if (!values.queries) throw new Error('batch requires --queries');
    if (values.queries === '-' && (values.lexicon === '-' || values.index === '-')) {
      throw new Error('batch requires separate inputs for the dictionary or index and query requests');
    }
    const model = loadModel(values);
    process.stdout.write(batchRows(readText(values.queries, 'queries'), model));
  }
}

process.stdout.on('error', error => {
  if (error.code === 'EPIPE') process.exit(0);
  throw error;
});
try {
  main(process.argv.slice(2));
} catch (error) {
  console.error(`metric-lexicon: ${error.message}`);
  process.exitCode = 2;
}
