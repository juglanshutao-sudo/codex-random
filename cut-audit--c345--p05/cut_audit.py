"""Read-only CMX 3600 picture-cut handoff report."""
import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.dont_write_bytecode = True
from timecode_math import frame_number

RATES = {
    '24': (24, '24'), '25': (25, '25'), '30': (30, '30'),
    '48': (48, '48'), '50': (50, '50'), '60': (60, '60'),
    '23.976': (24, '24000/1001'), '24000/1001': (24, '24000/1001'),
    '29.97': (30, '30000/1001'), '30000/1001': (30, '30000/1001'),
    '59.94': (60, '60000/1001'), '60000/1001': (60, '60000/1001'),
}
FRAC_DROP = {'30000/1001', '60000/1001'}
VIDEO = {'V', 'B'}
AUDIO = re.compile(r'(?:A|AA|A[1-4](?:/A[1-4])*)')
NAME = re.compile(r'^\*?\s*FROM CLIP NAME:\s*(.*)$', re.I)
FCM = re.compile(r'FCM:\s*(NON-DROP FRAME|DROP FRAME)\s*$', re.I)
COLUMNS = ('line','event','reel','track','clip','black','source_in','source_out',
           'record_in','record_out','source_start','source_end','record_start',
           'record_end','source_duration','record_duration')

@dataclass
class Group:
    event: str
    lines: list = field(default_factory=list)
    clip: str = ''
    motion: list = field(default_factory=list)
    audio_channels: list = field(default_factory=list)

def issue(code, line, message, **details):
    return {'code': code, 'line': line, 'message': message, **details}

def count_mode(lines, rate, override):
    declared = None
    for number, raw in enumerate(lines, 1):
        if not raw.strip().upper().startswith('FCM:'):
            continue
        match = FCM.fullmatch(raw.strip())
        if not match:
            return None, issue('COUNT_MODE', number, '不能解读 FCM 计数方式', raw=raw)
        mode = 'df' if match[1].upper() == 'DROP FRAME' else 'ndf'
        if declared and mode != declared:
            return None, issue('COUNT_MODE', number, '单份报告只支持统一的 FCM 计数方式', raw=raw)
        if override != 'auto' and override != mode:
            return None, issue('COUNT_MODE', number, '--mode 与 FCM 不一致', raw=raw)
        if mode == 'df' and rate not in FRAC_DROP:
            return None, issue('COUNT_MODE', number, 'DF 需要 30000/1001 或 60000/1001', raw=raw)
        declared = mode
    mode = declared or (override if override != 'auto' else None)
    if mode == 'df' and rate not in FRAC_DROP:
        return None, issue('COUNT_MODE', None, '所选帧率不支持 DF')
    if not mode and rate in FRAC_DROP:
        return None, issue('COUNT_MODE', None, '此帧率可用两种计数，文件无 FCM，请传 --mode df 或 ndf')
    return mode or 'ndf', None

def records(lines):
    """Yield event groups or unknown lines, delaying cuts until M2/transition is known."""
    current = None
    for number, raw in enumerate(lines, 1):
        s = raw.strip()
        upper = s.upper()
        if not s or upper.startswith(('TITLE:', 'FCM:')):
            continue
        fields = s.split()
        if fields[0].isascii() and fields[0].isdecimal():
            if current is None or fields[0] != current.event:
                if current is not None:
                    yield current
                current = Group(fields[0])
            current.lines.append((number, raw, fields))
            continue
        name = NAME.fullmatch(s)
        if name:
            if current is not None:
                current.clip = name[1]
            continue
        if s.startswith('*'):
            continue
        channel = re.fullmatch(r'AUD\s+([1-9][0-9]*)', s, re.I)
        if channel and current and all(len(f) >= 4 and AUDIO.fullmatch(f[2].upper())
                                       for _, _, f in current.lines):
            current.audio_channels.append(dict(event=current.event, line=number, raw=raw,
                                               channel=channel[1]))
            continue
        if fields[0].upper() == 'M2' and current is not None:
            current.motion.append((number, raw))
            continue
        if current is not None:
            yield current
            current = None
        yield issue('UNKNOWN_LINE', number, '未识别的行中断画面连续性检查', raw=raw)
    if current is not None:
        yield current

def interpret(group, base, drop):
    """Return a cut, an isolated audio group, or a barrier issue."""
    rows = group.lines
    if all(len(fields) >= 4 and AUDIO.fullmatch(fields[2].upper()) for _,_,fields in rows):
        return 'audio', None
    line, raw, fields = rows[0]
    if len(rows) > 1 or group.motion:
        evidence = [{'line': n,'raw': s} for n,s,_ in rows]
        evidence += [{'line': n,'raw': s} for n,s in group.motion]
        return 'barrier', issue('UNSUPPORTED_EVENT', line, '成组转场、重复事件或变速须回原单检查',
                                event=group.event, evidence=evidence)
    if len(fields) < 4:
        return 'barrier', issue('MALFORMED_EVENT', line, '事件行缺字段', raw=raw)
    event, reel, track, kind = fields[:4]
    if track.upper() not in VIDEO or kind.upper() != 'C':
        return 'barrier', issue('UNSUPPORTED_EVENT', line, '只审计单画面轨的硬切', raw=raw)
    if len(fields) != 8:
        return 'barrier', issue('MALFORMED_EVENT', line, '硬切必须有四个时码', raw=raw)
    try:
        si, so, ri, ro = (frame_number(label,base,drop) for label in fields[4:])
    except ValueError as error:
        return 'barrier', issue('INVALID_TIMECODE', line, str(error), raw=raw)
    if so <= si or ro <= ri:
        return 'barrier', issue('INVALID_RANGE', line, '范围非正或跨日，需要人工确定', raw=raw)
    cut = dict(zip(COLUMNS, (line, event, reel, track, group.clip, reel.upper()=='BL',
                            *fields[4:], si, so, ri, ro, so-si, ro-ri)))
    cut['raw'] = raw
    return 'cut', cut

def coverage(cuts):
    """Check the union frontier inside a contiguous block of known picture events."""
    for prev, current in zip(cuts, cuts[1:]):
        if current['record_start'] < prev['record_start']:
            yield issue('RECORD_ORDER', current['line'], '记录入点逆序；在此连续段内按成片坐标复核',
                        related_line=prev['line'])
    frontier = None
    for cut in sorted(cuts, key=lambda c: c['record_start']):
        if frontier is not None:
            left, right = cut['record_start'], frontier['record_end']
            if left > right:
                yield issue('GAP', cut['line'], '成片区间未被画面覆盖', related_line=frontier['line'],
                            start=right, end=left, frames=left-right)
            elif left < right:
                end = min(right,cut['record_end'])
                yield issue('OVERLAP', cut['line'], '画面区间与前面覆盖重复', related_line=frontier['line'],
                            start=left, end=end, frames=end-left)
        if frontier is None or cut['record_end'] > frontier['record_end']:
            frontier = cut

def audit(text, rate_arg, override='auto'):
    base,rate = RATES[rate_arg]
    lines = text.removeprefix('\ufeff').splitlines()
    mode, error = count_mode(lines,rate,override)
    title = next((s.strip().partition(':')[2].strip() for s in lines if s.strip().upper().startswith('TITLE:')), '')
    report = {'schema':1, 'title':title, 'rate':rate, 'mode':mode, 'cuts':[], 'issues':[],
              'audio_events':0, 'audio_annotations':[], 'segments':[], 'barriers':0}
    if error:
        report['issues'].append(error)
        return report
    segment = []

    def close_segment():
        if not segment:
            return
        diagnostics = list(coverage(segment))
        report['issues'].extend(diagnostics)
        start = min(c['record_start'] for c in segment)
        end = max(c['record_end'] for c in segment)
        gaps = sum(i['frames'] for i in diagnostics if i['code'] == 'GAP')
        union = end - start - gaps
        report['segments'].append(dict(first_line=segment[0]['line'], last_line=segment[-1]['line'],
                                       start=start, end=end, covered=union, gap_frames=gaps,
                                       extra_layers=sum(c['record_duration'] for c in segment)-union))
        segment.clear()

    for record in records(lines):
        kind, data = interpret(record,base,mode=='df') if isinstance(record,Group) else ('barrier', record)
        if kind == 'audio':
            report['audio_events'] += 1
            report['audio_annotations'].extend(record.audio_channels)
        elif kind == 'barrier':
            close_segment()
            report['issues'].append(data)
            report['barriers'] += 1
        else:
            cut = data
            report['cuts'].append(cut)
            segment.append(cut)
            if cut['source_duration'] != cut['record_duration']:
                report['issues'].append(issue('DURATION_MISMATCH', cut['line'], '源时长与成片时长不等',
                                              source=cut['source_duration'], record=cut['record_duration']))
    close_segment()
    if not report['cuts']:
        report['issues'].append(issue('NO_PICTURE_CUTS',None,'没有可核验的视频硬切'))
    report['issues'].sort(key=lambda item: item['line'] if item['line'] is not None else len(lines)+1)
    return report

def diagnoses(report, stream):
    for item in report['issues']:
        where = f"L{item['line']}" if item['line'] else '文件'
        if 'related_line' in item:
            where += f" ↔ L{item['related_line']}"
        details = ''
        if 'start' in item:
            details = f" [{item['start']}, {item['end']}) 共 {item['frames']} 帧"
        if 'source' in item:
            details = f" 素材 {item['source']} 帧 / 成片 {item['record']} 帧"
        print(f"{where}  {item['code']}  {item['message']}{details}",file=stream)

def write_report(report, fmt):
    if fmt == 'json':
        print(json.dumps(report,ensure_ascii=False,indent=2))
    elif fmt == 'csv':
        writer = csv.DictWriter(sys.stdout,fieldnames=COLUMNS,extrasaction='ignore',lineterminator='\n')
        writer.writeheader()
        for cut in report['cuts']:
            # Neutralise spreadsheet formulas; JSON retains verbatim text.
            safe = {k: ("'" + v if isinstance(v,str) and v.lstrip().startswith(('=', '+', '-', '@')) else v)
                    for k,v in cut.items()}
            writer.writerow(safe)
        diagnoses(report,sys.stderr)
    else:
        print(f"{report['title'] or '无标题'} | {report['rate']} fps | {report['mode'] or '计数待确认'}")
        print(f"视频硬切 {len(report['cuts'])}，跳过音频事件 {report['audio_events']}，"
              f"中断 {report['barriers']}，待复核 {len(report['issues'])}")
        for group in report['segments']:
            print(f"L{group['first_line']}–L{group['last_line']} 连续段：净覆盖 {group['covered']} 帧，"
                  f"缺口 {group['gap_frames']} 帧，重复图层 {group['extra_layers']} 帧")
        for cut in report['cuts']:
            print(f"L{cut['line']}  #{cut['event']} {cut['reel']}  {cut['record_in']} → {cut['record_out']}  "
                  f"{cut['record_duration']} 帧  {cut['clip']}")
        diagnoses(report,sys.stdout)

def main():
    parser = argparse.ArgumentParser(description='逐帧审查 CMX 3600 单轨画面硬切，保留交接原行。')
    parser.add_argument('input', help='UTF-8 EDL 路径；- 读标准输入')
    parser.add_argument('--rate',required=True,choices=RATES,help='从导出工程取得的帧率')
    parser.add_argument('--mode',choices=('auto','df','ndf'),default='auto',help='无 FCM 时指定计数方式')
    parser.add_argument('--format',choices=('text','json','csv'),default='text')
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read() if args.input == '-' else Path(args.input).read_bytes()
        report = audit(raw.decode('utf-8-sig'),args.rate,args.mode)
        write_report(report,args.format)
    except (UnicodeError,OSError) as error:
        parser.exit(2,f'读取或输出失败：{error}\n')
    return 1 if report['issues'] else 0

if __name__=='__main__':
    raise SystemExit(main())
