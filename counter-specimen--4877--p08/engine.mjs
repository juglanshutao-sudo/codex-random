const LIMIT = 512;
const MAX_INT = 2147483647;
const graphemes = new Intl.Segmenter('und', {granularity: 'grapheme'});
const customName = /^cs-[a-z][a-z0-9-]{0,47}$/;
const systems = ['alphabetic', 'numeric', 'fixed', 'cyclic', 'symbolic', 'additive'];
const count = s => Array.from(s).length;
const clusters = s => Array.from(graphemes.segment(s)).length;

function requireThat(ok, message) {
  if (!ok) throw new Error(message);
}
export function integer(n, where) {
  requireThat(Number.isInteger(n) && n >= -2147483648 && n <= MAX_INT, where + ' 需要 32 位有符号整数');
  return n;
}
function string(s, where) {
  requireThat(typeof s === 'string' && count(s) <= 32 && !/[\p{Cc}\p{Cs}]/u.test(s),
    where + ' 需要至多 32 个 Unicode 标量的字符串，不能含控制字符或孤立代理项');
}
function list(a, min, max, where) {
  requireThat(Array.isArray(a) && a.length >= min && a.length <= max, where + ' 数组长度应为 ' + min + '…' + max);
}
function descriptor(name, input) {
  requireThat(input !== null && typeof input === 'object' && !Array.isArray(input), name+' 需要描述符对象');
  const d = {...input};
  requireThat(systems.includes(d.system), name+' system 不在支持范围');
  const fields = ['system','prefix','suffix','negative','pad','range','fallback',d.system === 'additive' ? 'additiveSymbols' : 'symbols'];
  if (d.system === 'fixed') fields.push('start');
  for (const key of Object.keys(d)) requireThat(fields.includes(key),name+' 未知或不适用字段 '+key);
  if (d.system === 'additive') {
    list(d.additiveSymbols,1,64,name+'.additiveSymbols');
    let previous = Infinity;
    for (const pair of d.additiveSymbols) {
      list(pair,2,2,'additiveSymbols 项');
      integer(pair[0],'weight');
      requireThat(pair[0] >= 0 && pair[0] < previous,'权重必须非负且严格递减');
      string(pair[1],'symbol');
      previous = pair[0];
    }
  } else {
    list(d.symbols,['numeric','alphabetic'].includes(d.system) ? 2 : 1,64,name+'.symbols');
    for (const s of d.symbols) string(s,'symbol');
  }
  const defaults = {start:1,pad:[0,''],negative:['-',''],range:'auto',prefix:'',suffix:'. ',fallback:'decimal'};
  for (const [key,v] of Object.entries(defaults)) if (!(key in d)) d[key]=v;
  integer(d.start,'start');
  string(d.prefix,'prefix');
  string(d.suffix,'suffix');
  list(d.negative,1,2,'negative');
  for (const s of d.negative) string(s,'negative');
  list(d.pad,2,2,'pad');
  integer(d.pad[0],'pad width');
  requireThat(d.pad[0]>=0 && d.pad[0]<=LIMIT,'pad width 应为 0…512');
  string(d.pad[1],'pad symbol');
  requireThat(typeof d.fallback==='string' && (d.fallback==='decimal' || customName.test(d.fallback)),'fallback 应为 cs- 名称或 decimal');
  if (d.range !== 'auto') {
    list(d.range,1,32,'range');
    for (const pair of d.range) {
      list(pair,2,2,'range 项');
      for (const end of pair) if (end !== null) integer(end,'range');
      requireThat((pair[0]??-Infinity) <= (pair[1]??Infinity),'range 下界超过上界');
    }
  }
  return d;
}

export function family(obj) {
  requireThat(obj && typeof obj==='object' && !Array.isArray(obj),'顶层需要样式名到描述符的 JSON 对象');
  const entries=Object.entries(obj);
  list(entries,1,64,'样式族');
  const f=new Map([['decimal',descriptor('decimal',{system:'numeric',symbols:Array.from('0123456789')})]]);
  for (const [name,d] of entries) {
    requireThat(customName.test(name),'样式名应以 cs- 开头，后接小写字母与可选小写字母、数字或连字符');
    f.set(name,descriptor(name,d));
  }
  return f;
}
function inRange(d,n) {
  if (d.range !== 'auto') return d.range.some(([a,b]) => n >= (a??-Infinity) && n <= (b??Infinity));
  if (d.system === 'additive') return n >= 0;
  if (['alphabetic','symbolic'].includes(d.system)) return n > 0;
  return true;
}
function repeat(s,n) {
  if (n*count(s)>LIMIT) return null;
  return s.length ? s.repeat(n) : '';
}
function initial(d,n) {
  const symbols=d.symbols;
  const base=symbols?.length;
  switch(d.system) {
    case 'cyclic': return symbols[((n-1)%base+base)%base];
    case 'fixed': return symbols[n-d.start] ?? undefined;
    case 'symbolic':
      if (n<=0) return undefined;
      return repeat(symbols[(n-1)%base],Math.ceil(n/base));
    case 'numeric':
    case 'alphabetic': {
      if (!n) return d.system === 'numeric' ? symbols[0] : undefined;
      let out='';
      while(n>0) {
        if (d.system==='alphabetic') n--;
        out=symbols[n%base]+out;
        n=Math.floor(n/base);
      }
      return out;
    }
    case 'additive': {
      if (!n) return d.additiveSymbols.find(([w]) => w===0)?.[1];
      let out='';
      for (const [w,s] of d.additiveSymbols) {
        if (!w) break;
        const part=repeat(s,Math.floor(n/w));
        if (part===null || count(out)+count(part)>LIMIT) return null;
        out+=part;
        n%=w;
      }
      return n===0 ? out : undefined;
    }
  }
}
function attempt(d,n) {
  if (!inRange(d,n)) return {reason:'outside-range'};
  const signed=n<0 && !['cyclic','fixed'].includes(d.system);
  const raw=initial(d,signed ? -n : n);
  if (raw===undefined) return {reason:'unrepresentable'};
  if (raw===null || count(raw)>LIMIT) return {reason:'length-limit'};
  const [left,right='']=signed ? d.negative : ['',''];
  const copies=Math.max(0,d.pad[0]-clusters(raw)-clusters(left)-clusters(right));
  const padding=repeat(d.pad[1],copies);
  if (padding===null) return {reason:'length-limit'};
  const representation=left+padding+raw+right;
  if (count(representation)>LIMIT) return {reason:'length-limit'};
  return {representation};
}
export function specimen(f,style,value) {
  integer(value,'value');
  requireThat(f.has(style),'未知的起始样式 '+style);
  const source=f.get(style);
  const trace=[];
  const visited=new Set();
  let name=style;
  for (;;) {
    if (!f.has(name) || visited.has(name)) {
      trace.push({style:name,reason:visited.has(name) ? 'cycle' : 'undefined-style'});
      name='decimal';
    }
    visited.add(name);
    const d=f.get(name);
    const result=attempt(d,value);
    if ('representation' in result) {
      trace.push({style:name,reason:'used'});
      const marker=source.prefix+result.representation+source.suffix;
      return {value,style,used:name,representation:result.representation,marker,
        codepoints:Array.from(marker,c=>'U+'+c.codePointAt(0).toString(16).toUpperCase().padStart(4,'0')),trace};
    }
    trace.push({style:name,reason:result.reason});
    name=d.fallback;
  }
}
