'use strict';
const {analyze,edit,parse,source,name,validate}=require('./score.cjs');
const {midi,wave}=require('./media.cjs');

const HELP = `SHOW                    two readings and the locked meeting
TABLE                   every sounding interval [start,end), including each solo tail
RULES [id]              note-by-note durations and reasons for both marks
MEET                    simultaneous onsets, with both source IDs
AT pulse                inspect each voice at a shared minima pulse
LOCK A-id B-id          follow these onsets through edits; UNLOCK removes the target
SOURCE [D4/s F4/s] ...  replace the line; fresh IDs and cleared lock, same settings
SET id pitch/form       change pitch or b/s/m on an existing sign
INSERT after-id note    insert after a source ID (0 for beginning)
CUT id                  remove an ungrouped and unlocked sign
GROUP left-id right-id  bracket two adjacent signs; UNGROUP id removes their brackets
MARKS A|B tempus prolatio   set each level to 2 or 3 independently
TRANSPOSE A|B semitones     set -48..48, within MIDI range
TEMPO minima/min        30..300; TITLE words... sets the composition title
UNDO                    return to the previous score or edit
SAVE path.json          save editable score; OPEN path.json loads it
EXPORT directory        score, vertical table, rule trace, three MIDI and three WAV files
EXPORT-MIDI directory   score, tables and MIDI only (any duration)
LISTEN a|b|mix          hear this reading via a local player when available
HELP                    show this list; QUIT exits`;

function sign(e){ return e?'#'+e.id+' '+name(e.key):'rest'; }
function target(r) {
  if (!r.lock) return 'Target unlocked. Use LOCK A-id B-id.';
  const [a,b]=r.lock, gap=b.start-a.start;
  return 'Target A #'+a.id+' @'+a.start+' / B #'+b.id+' @'+b.start+
    (gap===0?'  TOGETHER':'  '+(gap>0?'B':'A')+' enters '+Math.abs(gap)+' minima later');
}
function summary(s,r) {
  const lines=[s.title+'  |  '+s.bpm+' minima/min',source(s),''];
  const ids=s.notes.map(n=>n.id);
  // Partition the source into ten-sign systems for an ordinary 80-column terminal.
  for (let start=0;start<ids.length;start+=10) {
    const part=ids.slice(start,start+10);
    const row=(label,items)=>label.padEnd(7)+items.map(x=>String(x).padStart(7)).join('');
    lines.push(row('Source',part.map(id=>'#'+id)));
    for (let v=0;v<2;v++) {
      const events=r.voices[v].slice(start,start+10);
      lines.push(row((v?'B':'A')+' pitch',events.map(e=>name(e.key))));
      lines.push(row(' onset',events.map(e=>e.start)),row(' length',events.map(e=>e.duration)));
    }
    lines.push('');
  }
  s.voices.forEach((v,i)=>lines.push((i?'B':'A')+'  T='+v.tempus+'  P='+v.prolatio+
     '  transpose '+v.transpose+'  ends @'+r.ends[i]));
  lines.push(target(r),'Meetings @ '+r.meetings.map(s=>s.start).join(', '));
  return lines.join('\n');
}
function row(seg) {
  const cells=seg.sounding.map((e,i)=>sign(e)+(e?(seg.attack[i]?' on':' hold'):''));
  const event=seg.meet?'MEET':seg.interval===null?'solo':seg.interval===0?'unison':'overlap';
  return ('['+seg.start+','+seg.end+')').padEnd(13)+cells[0].padEnd(18)+cells[1].padEnd(18)+
    String(seg.interval===null?'--':seg.interval).padEnd(8)+event;
}
function table(r) {
  return ['minima       A                 B                 A-B st  relation',...r.segments.map(row)].join('\n');
}
function rules(r,id) {
  if (id!==undefined && !r.voices[0].some(e=>e.id===Number(id))) throw new Error('Unknown source ID.');
  const lines=['voice  id   pitch   form  [on,off)   length  rule / reason'];
  for (const [i,events] of r.voices.entries()) {
    for (const e of events.filter(e=>id===undefined||e.id===Number(id))) {
      lines.push((i?'B':'A')+'      '+String(e.id).padEnd(5)+name(e.key).padEnd(8)+e.form.padEnd(6)+
        ('['+e.start+','+e.end+')').padEnd(11)+String(e.duration).padEnd(8)+e.rule+' / '+e.reason);
    }
  }
  return lines.join('\n');
}
function artifacts(s,withAudio) {
  const r=analyze(s);
  const files={'score.json':JSON.stringify(s,null,2)+'\n','intervals.txt':table(r)+'\n','rules.txt':rules(r)+'\n'};
  for (const key of ['a','b','mix']) {
    files[key+'.mid']=midi(r,s.bpm,key);
    if (withAudio) files[key+'.wav']=wave(r,s.bpm,key);
  }
  return files;
}
function session(initial,io) {
  let s=validate(initial), history=[];
  function adopt(next) {
    history.push(s);
    if (history.length>100) history.shift();
    s=next;
  }
  function command(line) {
    const [token='',...args]=line.trim().split(/\s+/);
    const cmd=token.toLowerCase(), rest=args.join(' '), r=analyze(s);
    switch(cmd) {
      case '': case 'show': return summary(s,r);
      case 'help': return HELP;
      case 'table': return table(r);
      case 'rules': return rules(r,args[0]);
      case 'meet': return r.meetings.map(m=>'@'+m.start+'   A '+sign(m.sounding[0])+'  /  B '+sign(m.sounding[1])).join('\n');
      case 'at': {
        const t=Number(args[0]);
        if (args.length!==1 || !Number.isFinite(t) || t<0) throw new Error('Use AT with a nonnegative pulse.');
        const slice=r.segments.find(k=>k.start<=t&&t<k.end);
        if (!slice) return 'At '+t+': both voices have ended.';
        const voices=slice.sounding.map((e,i)=>(i?'B ':'A ')+sign(e)+
          (e?(e.start===t?' on':' hold'):''));
        const simultaneous=slice.meet && t===slice.start;
        const interval=slice.interval===null?'solo':'A-B '+slice.interval+' st';
        return 'At '+t+': '+voices.join(' / ')+(simultaneous?'  MEET':'')+'\n'+
          'Containing slice ['+slice.start+','+slice.end+'); '+interval;
      }
      case 'undo':
        if (!history.length) throw new Error('Nothing to undo.');
        s=history.pop(); return summary(s,analyze(s));
      case 'source': adopt(parse(rest,s)); return summary(s,analyze(s));
      case 'open': if (!rest) throw new Error('Provide a score path.'); adopt(validate(io.open(rest))); return summary(s,analyze(s));
      case 'save': if (!rest) throw new Error('Provide a score path.'); io.save(rest,JSON.stringify(s,null,2)+'\n'); return 'Saved '+rest;
      case 'export': case 'export-midi':
        if (!rest) throw new Error('Provide an export directory.');
        io.export(rest,artifacts(s,cmd==='export')); return 'Exported '+rest;
      case 'listen': {
        if (args.length!==1) throw new Error('Use LISTEN a, b or mix.');
        return io.listen(args[0],wave(r,s.bpm,args[0]));
      }
      default: adopt(edit(s,[cmd,...args])); return summary(s,analyze(s));
    }
  }
  return {command,current:()=>s};
}
module.exports={session,artifacts,summary,table,rules,HELP};
