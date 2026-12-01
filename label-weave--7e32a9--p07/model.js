(function (root) {
  'use strict';
  const NUMBER = /^(?:[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)$/;
  const MAX_LABELS = 5000;
  const ORDER = (a,b) => a.start - b.start || a.end - b.end || a.id - b.id;

  function numeric(raw) {
    const text = raw.trim();
    const n = Number(text);
    return NUMBER.test(text) && Number.isFinite(n) ? n : NaN;
  }

  function validFrequency(values) {
    return Array.isArray(values) && values.length === 2 &&
      values.every(n => Number.isFinite(n) && (n >= 0 || n === -1)) &&
      (values.includes(-1) || values[0] <= values[1]);
  }

  function parse(source) {
    const entries = [];
    source.replace(/^\uFEFF/u,'').split(/\r\n|\n|\r/u).forEach((row,index) => {
      if (row === '') return;
      const line = index + 1;
      const fields = row.split('\t');
      if (fields[0] === '\\') {
        const previous = entries.at(-1);
        const frequency = fields.slice(1).map(numeric);
        if (!previous || previous.line !== line - 1 || previous.frequency || !validFrequency(frequency)) {
          throw Error(`Line ${line}: expected a frequency pair after a label (-1 means undefined).`);
        }
        previous.frequency = frequency;
        return;
      }
      const [start,end] = fields.slice(0,2).map(numeric);
      if (fields.length < 3 || !Number.isFinite(start) || !Number.isFinite(end) || start < 0 || start > end) {
        throw Error(`Line ${line}: expected start, end and text separated by tabs, with 0 ≤ start ≤ end.`);
      }
      const label = fields.slice(2).join('\t');
      if (label.includes('\0')) throw Error(`Line ${line}: text contains a NUL character.`);
      entries.push({id:entries.length + 1,line,start,end,text:label});
    });
    if (!entries.length) throw Error('The label file is empty.');
    if (entries.length > MAX_LABELS) throw Error(`At most ${MAX_LABELS} labels per project.`);
    return entries;
  }

  function kind(entry) {
    return entry.start === entry.end ? 'P' : 'I';
  }

  function pack(labels) {
    return ['I','P'].flatMap(type => {
      const layers = [];
      for (const label of labels.filter(entry => kind(entry) === type).sort(ORDER)) {
        let layer = layers.find(({entries}) => type === 'P'
          ? entries.at(-1).start < label.start
          : entries.at(-1).end <= label.start);
        if (!layer) {
          layer = {key:type + (layers.length + 1),type,entries:[]};
          layers.push(layer);
        }
        layer.entries.push(label);
      }
      return layers;
    });
  }

  function project(filename,labels) {
    const end = Math.max(...labels.map(entry => entry.end));
    return {format:'label-weave/1',filename,labels,end:end || 1,assign:{},names:{}};
  }

  function layout(p) {
    const grouped = new Map();
    for (const tier of pack(p.labels)) {
      for (const e of tier.entries) {
        const key = p.assign[e.id] || tier.key;
        if (!new RegExp(`^${tier.type}[1-9][0-9]{0,3}$`).test(key)) throw Error(`Invalid tier for label ${e.id}.`);
        if (!grouped.has(key)) grouped.set(key,[]);
        grouped.get(key).push(e);
      }
    }
    const usedNames = new Set();
    return [...grouped.entries()].sort(([a],[b]) =>
      a[0].localeCompare(b[0]) || Number(a.slice(1)) - Number(b.slice(1))).map(([key,entries]) => {
      const type = key[0];
      const name = p.names[key] || (type === 'I' ? 'Intervals ' : 'Points ') + key.slice(1);
      if (usedNames.has(name)) throw Error(`Tier name “${name}” is already in use.`);
      usedNames.add(name);
      entries.sort(ORDER);
      entries.slice(1).forEach((entry,i) => {
        const last = entries[i];
        if (type === 'I' && entry.start < last.end) throw Error(`Label ${entry.id} overlaps label ${last.id} in ${name}.`);
        if (type === 'P' && entry.start === last.start) throw Error(`Labels ${entry.id} and ${last.id} have the same time in ${name}.`);
      });
      return {key,type,name,entries};
    });
  }

  function checkEnd(p) {
    const minimum = Math.max(...p.labels.map(e => e.end));
    if (!Number.isFinite(p.end) || p.end <= 0 || p.end < minimum) {
      throw Error(`Grid end must be positive and at least ${minimum} seconds.`);
    }
  }

  function edit(p,changes) {
    const next = {...p,...changes,
      names:{...p.names,...changes.names},assign:{...p.assign,...changes.assign}
    };
    checkEnd(next);
    layout(next);
    return next;
  }

  function isRecord(value) {
    return value && typeof value === 'object' && !Array.isArray(value);
  }

  function reopen(source) {
    const p = JSON.parse(source);
    if (!isRecord(p) || p.format !== 'label-weave/1' || typeof p.filename !== 'string' ||
        !Array.isArray(p.labels) || !isRecord(p.assign) || !isRecord(p.names)) {
      throw Error('Expected a Label Weave project.');
    }
    if (!p.labels.length) throw Error('The project contains an empty label list.');
    if (p.labels.length > MAX_LABELS) throw Error(`At most ${MAX_LABELS} labels per project.`);
    if (!p.labels.every((e,i) => isRecord(e) && e.id === i+1 &&
        Number.isSafeInteger(e.line) && e.line >= 1 &&
        Number.isFinite(e.start) && Number.isFinite(e.end) && e.start >= 0 && e.start <= e.end &&
        typeof e.text === 'string' && !/[\r\n\0]/u.test(e.text) &&
        (!Object.hasOwn(e,'frequency') || validFrequency(e.frequency)))) {
      throw Error('The project contains an invalid source label.');
    }
    for (const [id,key] of Object.entries(p.assign)) {
      if (!/^[1-9][0-9]*$/.test(id) || Number(id) > p.labels.length ||
          typeof key !== 'string' || (key !== '' && !/^[IP][1-9][0-9]{0,3}$/.test(key))) {
        throw Error('The project contains an invalid tier assignment.');
      }
    }
    for (const [key,name] of Object.entries(p.names)) {
      if (!/^[IP][1-9][0-9]{0,3}$/.test(key) || typeof name !== 'string' || /[\r\n\0]/u.test(name)) {
        throw Error('The project contains an invalid tier name.');
      }
    }
    checkEnd(p);
    layout(p);
    return p;
  }

  const quote = value => '"' + value.replaceAll('"','""') + '"';

  function textGrid(p) {
    const layers = layout(p);
    const out = ['File type = "ooTextFile"','Object class = "TextGrid"','','xmin = 0',`xmax = ${p.end}`,
      'tiers? <exists>',`size = ${layers.length}`,'item []:'];
    layers.forEach(({name,type,entries},index) => {
      const interval = type === 'I';
      out.push(`    item [${index+1}]:`,`        class = "${interval ? 'IntervalTier' : 'TextTier'}"`,
        `        name = ${quote(name)}`,'        xmin = 0',`        xmax = ${p.end}`);
      if (interval) {
        const complete = [];
        let cursor = 0;
        for (const e of entries) {
          if (cursor < e.start) complete.push({start:cursor,end:e.start,text:''});
          complete.push(e);
          cursor = e.end;
        }
        if (cursor < p.end) complete.push({start:cursor,end:p.end,text:''});
        out.push(`        intervals: size = ${complete.length}`);
        complete.forEach((e,i) => out.push(`        intervals [${i+1}]:`,`            xmin = ${e.start}`,
          `            xmax = ${e.end}`,`            text = ${quote(e.text)}`));
      } else {
        out.push(`        points: size = ${entries.length}`);
        entries.forEach((e,i) => out.push(`        points [${i+1}]:`,`            number = ${e.start}`,
          `            mark = ${quote(e.text)}`));
      }
    });
    return out.join('\n') + '\n';
  }

  function audit(p) {
    const destinations = new Map(layout(p).flatMap(t => t.entries.map(e => [e.id,t])));
    const cells = value => {
      const raw = String(value);
      return typeof value === 'string' && /^[\s\uFEFF]*[=+@-]/u.test(raw) ? quote("'" + raw) : quote(raw);
    };
    const rows = p.labels.map(e => {
      const t = destinations.get(e.id);
      return [e.id,e.line,e.start,e.end,t.key,t.name,e.text,...(e.frequency || ['',''])].map(cells).join(',');
    });
    return ['source_id,source_line,start_s,end_s,tier_id,tier_name,label,low_hz,high_hz',...rows].join('\r\n') + '\r\n';
  }

  const api = {parse,pack,project,layout,edit,reopen,textGrid,audit,kind};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.LabelWeave = api;
})(globalThis);
