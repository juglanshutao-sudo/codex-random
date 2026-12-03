"""Reconcile actual samples against a regular grid and each edition handoff."""
from bisect import bisect_right
import csv
from dataclasses import dataclass, field
from datetime import timedelta
from html import escape

MICROSECOND = timedelta(microseconds=1)
COVER = ('period start_utc until_utc old_rating old_timeline_row old_table new_rating new_timeline_row '
         'new_table expected on_grid missing off_grid observed changed same unavailable '
         'missing_stage old_outside new_outside old_no_rating new_no_rating').split()
GAPS = 'period first_missing_utc last_missing_utc missing_slots old_timeline_row new_timeline_row'.split()


def utc(t):
    return t.isoformat().replace('+00:00', 'Z')


def write_csv(path, fields, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        out = csv.DictWriter(stream, fields)
        out.writeheader()
        out.writerows(rows)


def md(value):
    """Keep user labels on one line inside a plain Markdown table cell."""
    s = escape(str(value), quote=False).replace('\n', ' ').replace('\r', ' ')
    for token in ('\\', '`', '*', '_', '[', ']', '|', '#'):
        s = s.replace(token, '\\' + token)
    return s


@dataclass
class Span:
    row: dict
    next_slot: int
    end_slot: int
    gaps: list = field(default_factory=list)


class Coverage:
    def __init__(self, schedules, samples, start, until, cadence):
        self.anchor = start if start is not None else samples[0][0]
        self.step_us = cadence * 60_000_000
        if until is None:
            last_us = (samples[-1][0] - self.anchor) // MICROSECOND
            try:
                until = self.slot_time(last_us // self.step_us + 1)
            except OverflowError as exc:
                raise ValueError('provide --until within the supported timestamp range') from exc
        self.until = until
        edges = {self.anchor, until}
        for schedule in schedules.values():
            for period in schedule.periods:
                for t in (period.begin, period.end):
                    if self.anchor < t < until:
                        edges.add(t)
        self.edges = sorted(edges)
        self.spans = []
        for index, (a, b) in enumerate(zip(self.edges, self.edges[1:]), start=1):
            # First grid index >= a / >= b. The right edge belongs to the next span.
            first = self.first_slot(a)
            end = self.first_slot(b)
            row = {key: 0 for key in COVER}
            row.update(period=f'P{index:02d}', start_utc=utc(a), until_utc=utc(b), expected=end-first)
            for side, schedule in schedules.items():
                active = schedule.active(a)
                row[f'{side}_rating'] = active.rating if active else ''
                row[f'{side}_timeline_row'] = active.line if active else ''
                row[f'{side}_table'] = active.table if active else ''
            self.spans.append(Span(row, first, end))

    def first_slot(self, t):
        offset = (t - self.anchor) // MICROSECOND
        return -(-offset // self.step_us)

    def slot_time(self, index):
        return self.anchor + timedelta(microseconds=index * self.step_us)

    def missing_until(self, span, exclusive_slot):
        if exclusive_slot == span.next_slot:
            return
        size = exclusive_slot - span.next_slot
        r = span.row
        span.gaps.append(dict(period=r['period'], first_missing_utc=utc(self.slot_time(span.next_slot)),
                              last_missing_utc=utc(self.slot_time(exclusive_slot-1)), missing_slots=size,
                              old_timeline_row=r['old_timeline_row'], new_timeline_row=r['new_timeline_row']))
        r['missing'] += size
        span.next_slot = exclusive_slot

    def add(self, t, sample):
        span = self.spans[bisect_right(self.edges, t)-1]
        row = span.row
        slot, remainder = divmod((t - self.anchor) // MICROSECOND, self.step_us)
        row['observed'] += 1
        row[sample['comparison']] += 1
        row['missing_stage'] += int(not sample['stage'])
        for side in ('old', 'new'):
            status = sample[f'{side}_status']
            if status in ('outside', 'no_rating'):
                row[f'{side}_{status}'] += 1
        if remainder:
            row['off_grid'] += 1
        else:
            self.missing_until(span, slot)
            span.next_slot = slot + 1
            row['on_grid'] += 1
        return row['period'], 'off_grid' if remainder else 'on_grid'

    def finish(self, directory):
        for span in self.spans:
            self.missing_until(span, span.end_slot)
        rows = [span.row for span in self.spans]
        gaps = [gap for span in self.spans for gap in span.gaps]
        write_csv(directory / 'coverage.csv', COVER, rows)
        write_csv(directory / 'gaps.csv', GAPS, gaps)
        counts = {k: sum(r[k] for r in rows) for k in ('expected', 'on_grid', 'missing', 'off_grid')}
        counts.update(anchor_utc=utc(self.anchor), until_utc=utc(self.until), periods=len(rows),
                      missing_runs=len(gaps))
        return rows, gaps, counts


def impact_report(path, summary, periods, gaps, runs):
    meta, cov = summary['review_context'], summary['coverage']
    stage, flow = md(summary['stage_unit']), md(summary['flow_unit'])
    out = [
        f"# {md(summary['station'])} 站 · 率定换版影响复核单", '',
        f"案例 {md(meta['case_id'] or '未填写')}　记录时间 {md(meta['recorded_at_utc'] or '未填写')}",
        '', f"复核缘由　{md(meta['reason'] or '未填写')}", '',
        f"复核参数为瞬时流量（{flow}），输入为水位（{stage}），水尺基准 {md(summary['datum'])}。",
        f"核对窗从 {cov['anchor_utc']} 至 {cov['until_utc']}（含起、排终）；"
        f"以起点为采样网格原点，每 {summary['cadence_minutes']} 分钟一期。", '',
        f"网格应有 {cov['expected']} 笔，实到 {cov['on_grid']} 笔，缺行 {cov['missing']} 笔。"
        f"另收到偏离网格的 {cov['off_grid']} 笔。",
        f"收到的 {summary['samples']} 笔观测中，变化 {summary['changed']}、相同 {summary['same']}、"
        f"无法比较 {summary['unavailable']}。", '',
    ]
    peak = summary['peak_change']
    if peak:
        out.extend([f"全窗最大变化幅值为 {peak['magnitude_q']} {flow}，"
                    f"有符号差为 {peak['delta_q']} {flow}，首次出现于 {peak['time_utc']}。", ''])
    out.extend(['## 生效期交接对账', '',
                '| 交接段 | 起点 UTC | 终点 UTC（排除） | 原表／时段表行 | 修订表／时段表行 | 应有 | 实到格点 | 缺行 | 格外到样 | 变化／相同／无法比较 |',
                '|---|---|---|---|---|---:|---:|---:|---:|---|'])
    for r in periods:
        refs = [f"{md(r[s+'_rating'])}／{r[s+'_timeline_row']}" if r[s+'_rating'] else '无适用表'
                for s in ('old', 'new')]
        out.append(f"| {r['period']} | {r['start_utc']} | {r['until_utc']} | {refs[0]} | {refs[1]} "
                   f"| {r['expected']} | {r['on_grid']} | {r['missing']} | {r['off_grid']} "
                   f"| {r['changed']}／{r['same']}／{r['unavailable']} |")
    out.extend(['', '## 变化时段', ''])
    if runs:
        out.extend(['| 首次观测 UTC | 末次观测 UTC | 笔数 | 峰值时刻 UTC | 峰值有符号差 |',
                    '|---|---|---:|---|---:|'])
        for r in runs:
            out.append(f"| {r['first_utc']} | {r['last_utc']} | {r['samples']} "
                       f"| {r['peak_time_utc']} | {r['peak_delta_q']} |")
    elif summary['same']:
        out.append('可比样本的流量均相同。')
    else:
        out.append('该窗没有取得可进行两版比较的样本。')
    out.extend(['', '## 待查采样空档', ''])
    if gaps:
        for g in gaps:
            out.append(f"- {g['period']}　{g['first_missing_utc']} 至 {g['last_missing_utc']}，"
                       f"共缺 {g['missing_slots']} 个应有时间戳。")
    else:
        out.append('核对窗内每个预期时间戳均有输入行。')
    out.extend(['', '点开[逐笔依据](samples.csv)按交接段或 UTC 时刻查找原输入行、两版有效域与插值格点。'
                '[交接段明细](coverage.csv)分列空水位、两侧越界及无适用版次数，这些原因可重叠。',
                '空水位是已到样的空值；缺行代表该时刻没有输入行。偏离网格的观测参与流量比较。',
                '', '[输入摘要与指纹](summary.json) · [变化时段](affected.csv) · [缺行时段](gaps.csv)',
                '', '本单记录所选样本上的数值变化。审批还需核实受影响水位范围内的测流不确定度与站务记录。', ''])
    path.write_text('\n'.join(out), encoding='utf-8')
