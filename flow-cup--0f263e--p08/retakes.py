"""Write a technician's work list with measured evidence and sample context."""
import csv


ACTIONS = {
    'MASS_ORDER':'核对空罐、湿总重、干总重并确认同罐；必要时重称。',
    'MASS_INVALID':'回查天平记录与克单位，补有效的十进制质量。',
    'TIN_MISSING':'将称量与实体罐号对应后补录。',
    'DUPLICATE_TIN':'核对同一测次是否重复录入，确认独立罐号。',
    'BLOWS_INVALID':'回查闭槽计数，录入正整数。',
    'PL_HAS_BLOWS':'核实试验类别；塑限测次只需称量。',
    'NP_REQUIRES_NOTE_ONLY':'核对实测未成条的观察，清理混入的数值测量。',
    'NP_CONFLICT':'请实验员核对非塑性观察和同试样数值测量。',
    'LL_MISSING':'补多点液限原始记录，保留已有塑限。',
    'THREE_DISTINCT_COUNTS_REQUIRED':'补足至少三个不同闭槽击数的测次。',
    'REPEATED_BLOWS':'核对重复击数的罐号，另取稠度复测。',
    'EXTRAPOLATION':'调整含水量，补测 25 击另一侧的不同击数。',
    'COUNT_RANGE':'用 15–35 击的独立测次覆盖至少 10 击的跨度。',
    'COUNT_BANDS':'分别核对 15–25、20–30、25–35 三个区间的独立测次。',
    'NONDECREASING_FIT':'检查原罐和击数是否错配，重新确认闭槽观察。',
    'NEGATIVE_INTERSECTION':'检查含水率、击数及拟合点，重作缺乏物理意义的曲线。',
    'MOISTURE_REVERSAL':'回查这两罐的含水率与击数配对；确认后重做异常稠度测次。',
    'PL_REPEATS_REQUIRED':'补取独立搓条试份、烘干称量，凑足两份有效塑限。',
    'PL_SPREAD':'核对极端测值的罐号，再以独立试份复测塑限。',
}


def write_retakes(path, samples, spread):
    header = ['sample','test','issue','measurement_lines','context_lines','tins','evidence','action']
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        for s in samples:
            by_line = {r['line']:r for r in s['observations']}
            for issue in s['issues']:
                rows = [by_line[line] for line in issue['lines']]
                code = issue['code']
                if code == 'MOISTURE_REVERSAL':
                    detail = (f'{rows[0]["n"]}→{rows[1]["n"]} 击，'
                              f'含水率 {rows[0]["moisture_pct"]:.3f}→{rows[1]["moisture_pct"]:.3f}%，'
                              f'上升 {issue["increase_pp"]:.3f} pp，门槛 {issue["limit_pp"]:g} pp')
                elif code == 'PL_SPREAD':
                    valid = sorted((r for r in rows if not r['errors']),key=lambda r:r['moisture_pct'])
                    ends = [valid[0],valid[-1]]
                    detail = (f'{ends[0]["tin"]}={ends[0]["moisture_pct"]:.3f}%，'
                              f'{ends[1]["tin"]}={ends[1]["moisture_pct"]:.3f}%，'
                              f'极差 {s["pl_span_pp"]:.3f} pp，门槛 {spread:g} pp')
                elif code in ('MASS_ORDER','MASS_INVALID'):
                    r=rows[0]
                    detail=f'空罐 {r["tare_g"]} g，湿总重 {r["wet_g"]} g，干总重 {r["dry_g"]} g'
                elif code == 'PL_REPEATS_REQUIRED':
                    detail=f'已录 {len(rows)} 份独立塑限记录，至少需要 2 份'
                elif code == 'LL_MISSING':
                    detail='未录液限测量；上下文行用于定位该试样'
                elif rows:
                    detail='；'.join(f'{r["tin"] or r["test"]} / '+(
                        f'{r["blows"]} 击' if r['blows'] else f'输入行 {r["line"]}') for r in rows)
                else:
                    detail='没有可用测量行'
                writer.writerow([s['sample'],issue['scope'],code,
                                 ' '.join(map(str,issue['lines'])),' '.join(map(str,issue.get('context_lines',[]))),
                                 ' | '.join(r['tin'] for r in rows if r['tin']),detail,ACTIONS[code]])
