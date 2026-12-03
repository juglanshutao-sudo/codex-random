"""Attribute a second LoTW-format file to a local log, with conservative exact keys."""
from collections import defaultdict
from adif import location
from worksheet import CALL, MODE, band_of, contact, site_of, stamp, upper

AUDIT_COLUMNS = 'local_records lotw_records call utc mode submode logged_grids report_grids supported_grids result'.split()


def identities(records, at, band):
    index, unresolved = defaultdict(list), []
    for n, row in enumerate(records, 1):
        try:
            if site_of(row) != at or band_of(row) != band:
                continue
            call = upper(row,'CALL')
            mode = upper(row,'MODE') or upper(row,'APP_LOTW_MODE')
            submode = upper(row,'SUBMODE')
            # Validate all text we print into user-facing CSVs.
            if not CALL.fullmatch(call) or not MODE.fullmatch(mode) or submode and not MODE.fullmatch(submode):
                raise ValueError('缺少或无效对台呼号/模式')
            key = (call, stamp(row), mode, submode)
            index[key].append(n)
        except ValueError as e:
            unresolved.append((n, str(e)))
    return index, unresolved


def reconcile(local, history, header, report, at, band):
    if upper(header,'PROGRAMID') != 'LOTW':
        raise ValueError('--lotw 需要 PROGRAMID=LoTW 的原格式 ADI')
    local_index, _ = identities(local, at, band)
    report_index, issues = identities(report, at, band)
    by_record = defaultdict(dict)
    for item in history:
        by_record[item['record']][item['grid']] = item
        item['lotw_report_qso'] = ''
    audit = []
    for n, reason in issues:
        audit.append(('',n,'','','','','','','','报告身份资料异常：'+reason))
    for key in sorted(local_index.keys() | report_index.keys()):
        left = local_index.get(key, [])
        right = report_index.get(key, [])
        grid_set = set().union(*(by_record[n] for n in left))
        report_grids, supported = set(), set()
        for n in right:
            try:
                report_grids.update(g[:4] for g in location(report[n-1]))
            except ValueError:
                continue  # A missing or invalid reported grid supplies no candidate.
        if not left:
            result = '仅在 LoTW 报告中出现'
        elif not right:
            result = '无完全匹配报告'
        elif len(left) != 1 or len(right) != 1:
            result = '重复身份键，需人工区分'
        else:
            raw = report[right[0]-1]
            try:
                if upper(raw,'QSL_RCVD') != 'Y':
                    raise ValueError('报告未确认此通联')
                confirmed = contact(raw)
                report_grids = set(confirmed['grids'])
                if not grid_set:
                    raise ValueError('本地记录缺资料或不在地面使用范围')
                supported = grid_set & report_grids
                if grid_set == report_grids:
                    result = '逐格一致'
                elif supported:
                    result = '部分一致，请核对差异格'
                else:
                    result = '两档格号无交集，请核对地点'
                for grid in supported:
                    item = by_record[left[0]][grid]
                    item['source'] = 'paper checked + LoTW report' if item['source'] else 'LoTW report'
                    item['lotw_report_qso'] = right[0]
                    item['note'] = '本地通联与 LoTW 原报告逐格一致'
            except ValueError as e:
                result = '待核对：'+str(e)
        audit.append((' '.join(map(str,left)), ' '.join(map(str,right)), *key,
                      ' '.join(sorted(grid_set)), ' '.join(sorted(report_grids)),
                      ' '.join(sorted(supported)), result))
    return audit
