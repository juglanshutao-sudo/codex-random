"""Render an editor-facing comparison with references back to the source packages."""
from html import escape
from jsonio import encode


def code(value):
    # Cell content can contain publisher-provided markup, line breaks or table separators.
    safe = escape(str(value)).replace('|', '&#124;').replace('\n', '&#10;').replace('\r', '&#13;')
    return '<code>' + safe + '</code>'


def markdown(report):
    start, end = report['start'], report['end']
    sources = report['sources']
    ordered = list(sources)
    labels = {rid: 'S' + str(n) for n,rid in enumerate(ordered, 1)}

    def refs(ids):
        return '、'.join(labels[rid] for rid in ids) or '—'

    lines = ['# 采购公告两日期对照', '',
             f"采购过程 {code(report['ocid'])}，核对范围 {code(report['field_path'])}。", '',
             '| 截止点（含） | 截至该点的公告数 | 最近公告 |', '|---|---:|---|']
    for boundary in (start,end):
        rid = boundary['last_release_id']
        lines.append(f"| {code(boundary['cutoff'])} | {boundary['eligible_releases']} | {labels[rid] if rid else '尚无公告'} |")
    lines.extend(['', f"期间公告 {refs(report['interval_release_ids'])}。", ''])
    rows = report['changes']
    if rows:
        lines.extend([f'## {len(rows)} 条净变化','','| 字段或条目 | 操作 | 期初值 | 期末值 | 期初来源 | 期间来源 |',
                      '|---|---|---|---|---|---|'])
        for row in rows:
            op = row['operation']
            action = {'add':'新增','remove':'移除','replace':'修改'}[op]
            if row['kind'] == 'shared_item_order':
                action = '条目顺序变化'
            a = '缺失' if op == 'add' else code(encode(row['before']))
            b = '缺失' if op == 'remove' else code(encode(row['after']))
            lines.append(f"| {code(row['path'])} | {action} | {a} | {b} | {refs(row['baseline_sources'])} | {refs(row['interval_sources'])} |")
    else:
        lines.append('两个截止点在查询范围内的状态相同。')
    if report['restored']:
        lines.extend(['','## 期间改动后恢复的字段',''])
        for row in report['restored']:
            value = code(encode(row['value'])) if row['exists'] else '缺失'
            lines.append(f"- {code(row['path'])} 回到 {value}。期间来源 {refs(row['interval_sources'])}。")
    lines.extend(['','## 原始公告','','| 编号 | 公告 ID | 发布时间 | 本地包与位置 |','|---|---|---|---|'])
    for rid in ordered:
        src = sources[rid]
        lines.append(f"| {labels[rid]} | {code(rid)} | {code(src['date'])} | {code(src['source'])} |")
    if report['diagnostics']:
        lines.extend(['','## 输入诊断',''])
        lines.extend('- ' + code(note) for note in report['diagnostics'])
    return '\n'.join(lines)
