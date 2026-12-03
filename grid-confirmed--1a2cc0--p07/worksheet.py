"""Ground-contact review scoped to one station, location string and band."""
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
import re

from adif import location

# MHz ranges from the released ADIF band enumeration for supported VUCC bands.
BANDS = dict(zip('6m 2m 1.25m 70cm 33cm 23cm 13cm 9cm 6cm 3cm 1.25cm 6mm 4mm 2.5mm 2mm 1mm submm'.split(), [
    (50,54),(144,148),(222,225),(420,450),(902,928),(1240,1300),(2300,2450),
    (3300,3500),(5650,5925),(10000,10500),(24000,24250),(47000,47200),(75500,81000),
    (119980,123000),(134000,149000),(241000,250000),(300000,7500000)]))
CALL = re.compile(r'[A-Z0-9]+(?:/[A-Z0-9]+)*')
TIME = re.compile(r'[0-9]{4}(?:[0-9]{2})?')
DATE = re.compile(r'[0-9]{8}')
MODE = re.compile(r'[A-Z0-9][A-Z0-9 +./_-]*')


def upper(record, field):
    return record.get(field, '').strip().upper()


def band_of(record, rx=False):
    name = record.get('BAND_RX' if rx else 'BAND','').strip().lower()
    freq = record.get('FREQ_RX' if rx else 'FREQ','').strip()
    if freq:
        try:
            value = Decimal(freq)
        except InvalidOperation:
            raise ValueError('频率须为 MHz 数字') from None
        if not value.is_finite() or value <= 0:
            raise ValueError('频率须为有限正数')
        found = next((band for band,(lo,hi) in BANDS.items() if lo <= value <= hi), None)
        if found is None or name and name != found:
            raise ValueError('频率超出已支持地面波段或波段字段与频率不符')
        name = found
    if name and name not in BANDS:
        raise ValueError('所列波段不在支持的地面 VUCC 波段表内')
    return name


def stamp(record):
    date = upper(record, 'QSO_DATE')
    time = upper(record, 'TIME_ON')
    if not (DATE.fullmatch(date) and TIME.fullmatch(time)):
        raise ValueError('缺少或无效 QSO_DATE / TIME_ON')
    try:
        value = datetime.strptime(date + time.ljust(6,'0'), '%Y%m%d%H%M%S')
    except ValueError:
        raise ValueError('UTC 日期或时间无效') from None
    if value.year < 1983:
        raise ValueError('早于 1983-01-01')
    return value.isoformat(' ') + 'Z'


def station_call(record):
    standard = upper(record, 'STATION_CALLSIGN')
    legacy = upper(record, 'APP_LOTW_OWNCALL')
    if standard and legacy and standard != legacy:
        raise ValueError('本台呼号冲突：STATION_CALLSIGN 与 APP_LOTW_OWNCALL 不同')
    own = standard or legacy
    if not CALL.fullmatch(own):
        raise ValueError('缺少或无效本台 STATION_CALLSIGN')
    return own


def site_of(record):
    own = station_call(record)
    try:
        loc = location(record, 'MY_')
    except ValueError as e:
        raise ValueError(f'本台地点：{e}') from None
    return own + '@' + ','.join(loc)


def contact(record):
    call = upper(record,'CALL')
    if not CALL.fullmatch(call):
        raise ValueError('缺少或无效对台 CALL')
    if call.endswith('/AM') or station_call(record).endswith('/AM'):
        raise ValueError('航空移动通联')
    if upper(record,'SAT_NAME') or upper(record,'SAT_MODE') or upper(record,'PROP_MODE') == 'SAT':
        raise ValueError('卫星通联')
    if upper(record,'PROP_MODE') in ('RPT','INTERNET','IRL','ECH'):
        raise ValueError('中继或互联网辅助通联')
    if upper(record,'SWL') == 'Y' or upper(record,'QSO_COMPLETE') not in ('','Y'):
        raise ValueError('收听或未确定完成的双向通联')
    band = band_of(record)
    if not band:
        raise ValueError('缺少 BAND / FREQ')
    if band_of(record, rx=True) not in (None,'',band):
        raise ValueError('收发跨波段')
    mode = upper(record,'MODE') or upper(record,'APP_LOTW_MODE')
    if not MODE.fullmatch(mode):
        raise ValueError('缺少或无效 MODE')
    utc = stamp(record)
    try:
        grids = sorted({g[:4] for g in location(record)})
    except ValueError as e:
        raise ValueError(f'对台地点：{e}') from None
    return dict(band=band,call=call,mode=mode,utc=utc,grids=grids)


def inventory(records):
    sites, groups, issues = {}, Counter(), []
    for n, r in enumerate(records,1):
        try:
            sites[n] = site_of(r)
            band = band_of(r)
            if not band:
                raise ValueError('缺少 BAND / FREQ')
            groups[sites[n],band] += 1
        except ValueError as e:
            issues.append((n,str(e)))
    return sites, groups, issues


def make_sheet(records, header, at, band, inspected):
    history, pending, templates = [], [], []
    lotw_report = upper(header, 'PROGRAMID') == 'LOTW'
    outside = 0
    sites, available, _ = inventory(records)
    if not available[at,band]:
        raise ValueError('没有该地点与波段组合；先运行 list 读取可用组合')
    used = set()
    for n, r in enumerate(records,1):
        if n in sites and sites[n] != at:
            outside += 1
            continue
        try:
            tx = band_of(r)
            if tx and tx != band:
                outside += 1
                continue
            if n not in sites:
                site_of(r)
            q = contact(r)
        except ValueError as e:
            pending.append((n, str(e)))
            continue
        card = upper(r,'QSL_RCVD')
        lotw = upper(r,'LOTW_QSL_RCVD')
        if any(flag not in ('','Y','N','R','I','V') for flag in (card,lotw)):
            pending.append((n, '未知 QSL_RCVD 或 LOTW_QSL_RCVD 状态'))
            continue
        paper_received = card in ('Y','V') and upper(r,'QSL_RCVD_VIA') in ('','B','D','M')
        for grid in q['grids']:
            source, note = '', '尚无逐格确认'
            if lotw_report:
                if card == 'Y':
                    source, note = 'LoTW report', '报告中的对方地点'
            else:
                if paper_received:
                    templates.append((n,grid,q['call'],q['utc']))
                    note = '收到纸卡；需逐格核对'
                if lotw in ('Y','V'):
                    note += '；LoTW 标志缺少原报告地点'
                if (n,grid) in inspected:
                    if not paper_received:
                        raise ValueError(f'记录 {n} 的纸卡收件标志不支持核对结果')
                    if inspected[n,grid] != (q['call'],q['utc']):
                        raise ValueError(f'记录 {n} 的纸卡对台呼号或 UTC 与原日志不符')
                    source, note = 'paper checked','操作者逐格核对纸卡'
                    used.add((n,grid))
            item = dict(record=n,grid=grid,call=q['call'],utc=q['utc'],mode=q['mode'],
                        source=source,note=note,card_flag=card,lotw_flag=lotw)
            history.append(item)
    if set(inspected) != used:
        raise ValueError('纸卡核对表含不属于本日志、当前地点/波段或可复核纸卡的条目')
    return history, templates, pending, outside


def summarize(history):
    groups = defaultdict(list)
    for item in history:
        groups[item['grid']].append(item)
    sheet = []
    for grid, items in sorted(groups.items()):
        items.sort(key=lambda x: (x['utc'], x['record']))
        first = items[0]
        proof = next((x for x in items if x['source']), {})
        sheet.append(dict(grid=grid,status='有逐格证据' if proof else '待确认',
                          records=len(items),first_qso=first['record'],first_call=first['call'],
                          first_utc=first['utc'],proof_qso=proof.get('record',''),
                          proof_call=proof.get('call',''),proof_utc=proof.get('utc',''),
                          proof_source=proof.get('source',''),proof_report_qso=proof.get('lotw_report_qso','')))
    return sheet
