import {openSync,readSync,closeSync} from 'node:fs';
import {family,integer,specimen} from './engine.mjs';

import {audit} from './audit.mjs';

const help = '用法：node counter.mjs 样式族.json cs-名称 整数[,整数或起..止] [--json|--css|--audit]\n例：node counter.mjs examples/press.json cs-plate -2,0..5\n默认输出带码位与回退原因的 TSV，--css 输出整族可粘贴的 @counter-style。';
function readFamily(path) {
  const fd=openSync(path,'r');
  const buf=Buffer.alloc(131073);
  let size=0;
  try {
    while (size<buf.length) {
      const n=readSync(fd,buf,size,buf.length-size);
      if (!n) break;
      size+=n;
    }
  } finally { closeSync(fd); }
  if (size>131072) throw new Error('输入超过 128 KiB');
  const json=new TextDecoder('utf-8',{fatal:true}).decode(buf.subarray(0,size));
  return family(JSON.parse(json));
}
function values(spec) {
  const out=[];
  for (const part of spec.split(',')) {
    if (!/^-?\d+(?:\.\.-?\d+)?$/.test(part)) throw new Error('编号写成整数或闭区间，如 -2,0..5');
    const [a,b=a]=part.split('..').map(n=>integer(Number(n),'编号'));
    if (Math.abs(b-a)+1>256-out.length) throw new Error('一次最多 256 个编号');
    const step=a<=b ? 1 : -1;
    for (let n=a; ; n+=step) {
      out.push(n);
      if (n===b) break;
    }
  }
  return out;
}
// Hex escapes give CSS strings a reversible form even for quotes, backslashes or '<'.
function quote(s) {return '"'+Array.from(s,c=>'\\'+c.codePointAt(0).toString(16)+' ').join('')+'"';}
function css(f) {
  const out=[];
  for (const [name,d] of f) {
    if (name==='decimal') continue;
    const entries=[['system',d.system+(d.system==='fixed' ? ' '+d.start : '')]];
    if (d.symbols) entries.push(['symbols',d.symbols.map(quote).join(' ')]);
    else entries.push(['additive-symbols',d.additiveSymbols.map(([w,s])=>w+' '+quote(s)).join(', ')]);
    if (d.range !== 'auto') entries.push(['range',d.range.map(pair=>pair.map(n=>n??'infinite').join(' ')).join(', ')]);
    entries.push(['negative',d.negative.map(quote).join(' ')],['pad',d.pad[0]+' '+quote(d.pad[1])],
      ['prefix',quote(d.prefix)],['suffix',quote(d.suffix)],['fallback',d.fallback]);
    out.push('@counter-style '+name+' {\n'+entries.map(([k,v])=>'  '+k+': '+v+';').join('\n')+'\n}');
  }
  return out.join('\n\n');
}
try {
  const args=process.argv.slice(2);
  if (args.length===1 && ['-h','--help'].includes(args[0])) console.log(help);
  else {
    const [file,style,selection,format]=args;
    if (args.length<3 || args.length>4 || (format && !['--css','--json','--audit'].includes(format))) throw new Error(help);
    const f=readFamily(file);
    if (!f.has(style)) throw new Error('未知的起始样式 '+style);
    const selected=values(selection);
    if (format==='--css') console.log(css(f));
    else {
      const rows=selected.map(n=>specimen(f,style,n));
      if (format==='--audit') console.log(JSON.stringify(audit(rows),null,2));
      else if (format==='--json') console.log(JSON.stringify(rows,null,2));
      else {
        console.log('编号\tmarker（JSON 引号）\t完整码位\t样式轨迹');
        for (const r of rows) console.log([r.value,JSON.stringify(r.marker),r.codepoints.join(' '),r.trace.map(t=>t.style+'('+t.reason+')').join(' → ')].join('\t'));
      }
    }
  }
} catch (err) {
  console.error('counter: '+err.message);
  process.exitCode=2;
}
