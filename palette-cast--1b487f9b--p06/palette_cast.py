#!/usr/bin/env python3
"""Trace COLR v0 references in a standalone OpenType font."""
import argparse
import io
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

from fontTools.ttLib import TTFont

FOREGROUND = 0xFFFF
MAX_FONT = 64 * 1024 * 1024
MAX_REFS = 250_000
MAX_CELLS = 500_000

class AuditError(ValueError):
    """A precise and actionable input or selection failure."""


class Block:
    def __init__(self, name, data):
        self.name = name
        self.data = data

    def span(self, offset, length, field):
        if offset < 0 or length < 0 or offset + length > len(self.data):
            raise AuditError(f"{self.name}.{field}: [{offset}, {offset + length}) exceeds {len(self.data)} bytes")
        return self.data[offset:offset + length]

    def read(self, fmt, offset, field):
        return struct.unpack('>' + fmt, self.span(offset, struct.calcsize('>' + fmt), field))


def sfnt(data):
    full = Block('SFNT', data)
    magic = full.span(0, 4, 'signature')
    if magic not in (b'\0\1\0\0', b'OTTO'):
        raise AuditError('SFNT.signature: expected standalone TrueType or OpenType/CFF font')
    count, = full.read('H', 4, 'numTables')
    full.span(0, 12 + count * 16, 'directory')
    tables = {}
    for i in range(count):
        raw, _, start, size = full.read('4sIII', 12 + i * 16, f'table[{i}]')
        tag = raw.decode('latin1')
        if tag in tables:
            raise AuditError(f'SFNT.directory: duplicate table {tag!r}')
        tables[tag] = Block(tag, full.span(start, size, tag))
    for tag in ('COLR', 'CPAL', 'maxp'):
        if tag not in tables:
            raise AuditError(f'SFNT.directory: missing {tag}')
    return tables


def check_version(block, supported):
    version, = block.read('H', 0, 'version')
    if version not in supported:
        raise AuditError(f'{block.name}.version: unsupported {version}; supported {sorted(supported)}')
    return version


def metadata(data):
    try:
        with TTFont(io.BytesIO(data), lazy=True) as font:
            names = font.getGlyphOrder()
            cmap = font.getBestCmap() or {} if 'cmap' in font else {}
            codepoints = defaultdict(list)
            for cp, name in sorted(cmap.items()):
                codepoints[name].append(f'U+{cp:04X}')
            name_table = font['name'] if 'name' in font else None
            return names, codepoints, name_table
    except Exception as exc:
        raise AuditError(f'SFNT glyph/name/cmap metadata: {exc}') from exc


def inspect_tables(data):
    tables = sfnt(data)
    colr, cpal = tables['COLR'], tables['CPAL']
    check_version(colr, {0})
    version = check_version(cpal, {0, 1})
    num_glyphs, = tables['maxp'].read('H', 4, 'numGlyphs')
    nbase, bstart, lstart, nlayer = colr.read('HIIH', 2, 'header')
    nslot, npal, nrec, cstart = cpal.read('HHHI', 2, 'header')
    if not npal or not nslot:
        raise AuditError('CPAL.header: expected at least one palette and palette entry')
    head_end = 12 + npal * 2 + (12 if version == 1 else 0)
    cpal.span(0, head_end, 'header')
    if nrec and cstart < head_end:
        raise AuditError('CPAL.colorRecordsArrayOffset: overlaps header')
    records = [f'#{r:02X}{g:02X}{b:02X}{a:02X}' for b,g,r,a in
               struct.iter_unpack('BBBB', cpal.span(cstart, nrec * 4, 'colorRecords'))]
    starts = cpal.read(f'{npal}H', 12, 'colorRecordIndices')
    for i, start in enumerate(starts):
        if start + nslot > nrec:
            raise AuditError(f'CPAL.colorRecordIndices[{i}]: {start} + {nslot} exceeds {nrec} records')
    types, palette_ids, slot_ids = (None,) * 3
    if version == 1:
        extras = cpal.read('III', 12 + npal * 2, 'v1Offsets')
        arrays = []
        for off, count, fmt, field in zip(extras, (npal,npal,nslot), 'IHH', ('paletteTypes','paletteLabels','paletteEntryLabels')):
            if off and off < head_end:
                raise AuditError(f'CPAL.{field}: offset {off} overlaps header')
            arrays.append(cpal.read(f'{count}{fmt}', off, field) if off else None)
        types, palette_ids, slot_ids = arrays
    for start, end, field in ((bstart,nbase,'baseGlyphRecords'),(lstart,nlayer,'layerRecords')):
        if end and start < 14:
            raise AuditError(f'COLR.{field}: offset {start} overlaps header')
    bases = list(struct.iter_unpack('>HHH', colr.span(bstart, nbase * 6, 'baseGlyphRecords')))
    layers = list(struct.iter_unpack('>HH', colr.span(lstart, nlayer * 4, 'layerRecords')))
    for i, (gid, slot) in enumerate(layers):
        if gid >= num_glyphs:
            raise AuditError(f'COLR.layerRecords[{i}].glyphID: {gid} >= maxp.numGlyphs {num_glyphs}')
        if slot != FOREGROUND and slot >= nslot:
            raise AuditError(f'COLR.layerRecords[{i}].paletteIndex: {slot} >= CPAL.numPaletteEntries {nslot}')
    for i, (gid, start, length) in enumerate(bases):
        if gid >= num_glyphs or (i and bases[i-1][0] >= gid):
            raise AuditError(f'COLR.baseGlyphRecords[{i}].glyphID: {gid} outside maxp or not strictly increasing')
        if start + length > nlayer:
            raise AuditError(f'COLR.baseGlyphRecords[{i}].firstLayerIndex/numLayers: [{start}, {start+length}) exceeds {nlayer}')
    if sum(length for _,_,length in bases) > MAX_REFS:
        raise AuditError(f'COLR: expanded base/layer references exceed {MAX_REFS}')
    return version, nslot, starts, records, types, palette_ids, slot_ids, bases, layers, num_glyphs


def audit(path, glyph=None, palette=None, slot=None, record=None):
    with Path(path).open('rb') as source:
        data = source.read(MAX_FONT + 1)
    if len(data) > MAX_FONT:
        raise AuditError(f'SFNT: file exceeds {MAX_FONT} bytes')
    version, nslot, starts, records, types, pids, sids, bases, layers, num_glyphs = inspect_tables(data)
    names, codepoints, labels = metadata(data)
    if len(names) != num_glyphs:
        raise AuditError('maxp.numGlyphs: differs from glyph order length')
    def label(ids, i):
        if ids and ids[i] != FOREGROUND and labels:
            return labels.getDebugName(ids[i])
        return None
    if record is not None:
        if any(value is not None for value in (glyph, palette, slot)):
            raise AuditError('selection.record: use separately from glyph, palette and slot')
        if not 0 <= record < len(records):
            raise AuditError(f'selection.record: expected 0..{len(records)-1}')
        positions = []
        uses_by_slot = {}
        for p, start in enumerate(starts):
            index = record - start
            if 0 <= index < nslot:
                positions.append({'palette':p, 'slot':index, 'palette_name':label(pids,p),
                                  'slot_name':label(sids,index)})
                uses_by_slot.setdefault(index, [])
        for gid, first, length in bases:
            for order in range(length):
                layer_gid, index = layers[first + order]
                if index in uses_by_slot and index != FOREGROUND:
                    uses_by_slot[index].append({'base':names[gid], 'order':order,
                                                'layer':names[layer_gid]})
        return {'schema':1, 'scope':'CPAL physical record', 'record':record,
                'rgba':records[record], 'positions':positions, 'uses_by_slot':uses_by_slot}
    selected = list(range(len(starts))) if palette is None else [palette]
    if any(i < 0 or i >= len(starts) for i in selected):
        raise AuditError(f'selection.palette: expected 0..{len(starts)-1}')
    if slot is not None and (slot < 0 or slot >= nslot):
        raise AuditError(f'selection.slot: expected 0..{nslot-1}')
    chosen = None
    if glyph is not None:
        by_name = {names[g]:g for g,_,_ in bases}
        by_cp = {u:g for g,_,_ in bases for u in codepoints[names[g]]}
        if glyph.startswith('gid:') and glyph[4:].isdecimal():
            chosen = int(glyph[4:])
        elif glyph.upper().startswith('U+'):
            try:
                chosen = by_cp.get(f'U+{int(glyph[2:],16):04X}')
            except ValueError:
                pass
        else:
            chosen = by_name.get(glyph)
        if chosen not in {g for g,_,_ in bases}:
            raise AuditError(f'selection.glyph: {glyph!r} does not identify a COLR v0 base glyph')
    displayed = [(g,s,n) for g,s,n in bases if chosen is None or g == chosen]
    if (sum(n for _,_,n in displayed) + (nslot if slot is None else 1)) * len(selected) > MAX_CELLS:
        raise AuditError(f'selection: color expansion exceeds {MAX_CELLS} cells; select --palette, --glyph or --slot')
    def colors(index):
        return [{'palette':p,'record':starts[p]+index,'rgba':records[starts[p]+index]} for p in selected]
    used = defaultdict(list)
    seen = set()
    traces = []
    for gid, start, count in bases:
        trace = []
        for order in range(count):
            i = start + order
            layer_gid, index = layers[i]
            seen.add(i)
            used[index].append({'base_gid':gid,'base':names[gid],'order':order,'record':i,'layer_gid':layer_gid})
            if (chosen is None or chosen == gid) and (slot is None or index == slot):
                trace.append({'order':order,'record':i,'layer_gid':layer_gid,'layer':names[layer_gid],
                              'slot':None if index == FOREGROUND else index,'source':'foreground' if index == FOREGROUND else 'CPAL',
                              'colors':[] if index == FOREGROUND else colors(index)})
        if (chosen is None or chosen == gid) and (slot is None or trace):
            traces.append({'gid':gid,'name':names[gid],'unicode':codepoints[names[gid]],'first_record':start,
                           'layer_count':count,'layers':trace})
    return {'schema':1,'scope':'standalone SFNT / COLR v0 static layer references','colr_version':0,'cpal_version':version,
            'counts':{'base_glyphs':len(bases),'layer_records':len(layers),'layer_references':sum(n for _,_,n in bases),
                      'slots':nslot,'palettes':len(starts),'color_records':len(records)},
            'selection':{'glyph':glyph,'palette':palette,'slot':slot},
            'palettes':[{'index':p,'first_record':starts[p],'name':label(pids,p),'type_flags':types[p] if types else None} for p in selected],
            'glyphs':traces,
            'slots':[{'slot':k,'name':label(sids,k),'colors':colors(k),'uses':used[k]} for k in (range(nslot) if slot is None else [slot])],
            'foreground_uses':used[FOREGROUND],'unused_slots':[k for k in range(nslot) if not used[k]],
            'unreachable_layer_records':[i for i in range(len(layers)) if i not in seen]}


def text_report(report):
    if report['scope'] == 'CPAL physical record':
        yield f"本文件物理色记录 {report['record']}  {report['rgba']}"
        for entry in report['positions']:
            yield f"  P{entry['palette']} / S{entry['slot']}  {entry['slot_name'] or ''}"
        if not report['positions']:
            yield '  没有色板引用此物理记录'
        for index, uses in report['uses_by_slot'].items():
            names = ', '.join(f"{u['base']}@{u['order']}" for u in uses) or '无引用'
            yield f'  槽 {index} 的全部基字层  {names}'
        return
    n=report['counts']
    yield f"COLR v0 · CPAL v{report['cpal_version']} | {n['base_glyphs']} 基字 / {n['layer_records']} 层记录 / {n['layer_references']} 处层引用"
    yield '色板  ' + '  '.join(f"P{p['index']} {p['name'] or '无标签'} (起始记录 {p['first_record']})" for p in report['palettes'])
    def swatches(row):
        return '  '.join(f"P{e['palette']}={e['rgba']}[色记录{e['record']}]" for e in row['colors'])
    yield '\n基字 → 层 → 槽位（自底向上，序号从 0 起）'
    for base in report['glyphs']:
        yield f"{base['name']}  gid:{base['gid']}  {' '.join(base['unicode'])}  层区间 [{base['first_record']}, {base['first_record']+base['layer_count']})"
        for row in base['layers']:
            fill='应用前景 0xFFFF' if row['slot'] is None else f"槽 {row['slot']}  {swatches(row)}"
            yield f"  {row['order']}  记录 {row['record']}  {row['layer']} (gid:{row['layer_gid']})  {fill}"
    yield '\n槽位 → 全字体受影响层（与基字筛选无关）'
    for row in report['slots']:
        uses=', '.join(f"{u['base']}@{u['order']}" for u in row['uses']) or '无引用'
        yield f"  {row['slot']} {row['name'] or ''}  {uses}  {swatches(row)}"
    yield '全字体应用前景  ' + (', '.join(f"{u['base']}@{u['order']}" for u in report['foreground_uses']) or '无')
    yield '全字体 v0 层未引用槽位  ' + (', '.join(map(str,report['unused_slots'])) or '无')
    if report['unreachable_layer_records']:
        yield '未被基字引用的层记录  ' + ', '.join(map(str,report['unreachable_layer_records']))


def main(argv=None):
    parser=argparse.ArgumentParser(description='字形取色清单 · COLR v0 / CPAL 引用审计')
    parser.add_argument('font',type=Path,help='独立 TTF/OTF')
    parser.add_argument('--glyph',help='基字名、gid:整数或 U+十六进制')
    parser.add_argument('--palette',type=int,help='单一色板编号，从 0 起')
    parser.add_argument('--slot',type=int,help='仅看指定槽的层与全字体受影响清单')
    parser.add_argument('--record',type=int,help='追溯本文件一个物理色记录的全部色板、槽及基字层')
    parser.add_argument('--json',action='store_true',help='结构化 JSON')
    args=parser.parse_args(argv)
    try:
        report=audit(args.font,args.glyph,args.palette,args.slot,args.record)
        print(json.dumps(report,ensure_ascii=False,indent=2) if args.json else '\n'.join(text_report(report)))
        return 0
    except (AuditError,OSError) as exc:
        print(str(exc),file=sys.stderr)
        return 2

if __name__=='__main__':
    sys.exit(main())
