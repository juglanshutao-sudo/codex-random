"""Offline ADI → per-band grid and evidence tables."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from adif import parse
from worksheet import BANDS, inventory, make_sheet, summarize, upper
from reconcile import AUDIT_COLUMNS, reconcile

CARD_HEADER = 'source_sha256 record grid call utc checked'.split()
GRID_HEADER = 'grid status records first_qso first_call first_utc proof_qso proof_call proof_utc proof_source'.split()
EVIDENCE_HEADER = 'record grid call utc mode source note card_flag lotw_flag'.split()


def card_checks(path, digest):
    verified, seen = {}, set()
    if path:
        with path.open(encoding='utf-8-sig',newline='') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != CARD_HEADER:
                raise ValueError('纸卡模板列名不匹配')
            for line,row in enumerate(reader, 2):
                if None in row or None in row.values() or row['source_sha256'] != digest:
                    raise ValueError(f'纸卡表第 {line} 行列数或日志指纹不匹配')
                key = int(row['record']), row['grid'].strip().upper()
                if key in seen:
                    raise ValueError(f'纸卡表第 {line} 行重复')
                seen.add(key)
                mark = row['checked'].strip().upper()
                if mark not in ('Y',''):
                    raise ValueError(f'纸卡表第 {line} 行 checked 只允许 Y 或空白')
                if mark == 'Y':
                    verified[key] = row['call'], row['utc']
    return verified


def csv_file(folder, name, header, rows):
    with (folder/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description='由 ADI 日志准备地面通联方格与逐格确认证据。')
    sub = parser.add_subparsers(dest='command',required=True)
    for name,helptext in [('list','列出本台呼号、地点与波段'),('report','生成单一地点和波段的方格报告')]:
        p = sub.add_parser(name, help=helptext)
        p.add_argument('adi',type=Path,help='ASCII ADIF .adi 文件')
        if name == 'list':
            p.add_argument('--issues',type=Path,help='将全部地点或波段问题写入一个新的 CSV')
        if name == 'report':
            p.add_argument('--at',required=True,help='从 list 复制 呼号@完整本台格')
            p.add_argument('--band',required=True,type=str.lower,choices=list(BANDS))
            p.add_argument('--lotw',type=Path,help='与本地日志逐条对账的 LoTW 原格式报告')
            p.add_argument('--cards',type=Path,help='已核对的 paper-template.csv')
            p.add_argument('--out',required=True,type=Path,help='要新建的报告目录')
    args = parser.parse_args()
    try:
        raw = args.adi.read_bytes()
        digest = sha256(raw).hexdigest()
        header, records = parse(raw)
        if args.command == 'list':
            _, sites, issues = inventory(records)
            print(f'原始记录 {len(records)} 条 · 可定位的呼号/地点/波段组合 {len(sites)} 个')
            for (site,band),count in sorted(sites.items()):
                print(f'{site:28} {band:8} {count} 条（未排除卫星等记录）')
            if args.issues:
                with args.issues.open('x',encoding='utf-8-sig',newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['record','reason'])
                    writer.writerows(issues)
                print(f'资料问题已写入 {args.issues}')
            if issues:
                print(f'需补资料或超出支持范围 {len(issues)} 条')
                for n,msg in issues[:10]:
                    print(f'  #{n}  {msg}')
            return
        at = args.at.strip().upper()
        cards = card_checks(args.cards,digest)
        hist,templates,pending,outside = make_sheet(records,header,at,args.band,cards)
        grid_header, evidence_header = GRID_HEADER, EVIDENCE_HEADER
        audit, report_digest = [], ''
        if args.lotw:
            if upper(header, 'PROGRAMID') == 'LOTW':
                raise ValueError('--lotw 附在普通日志上；单一 LoTW 报告可直接导入')
            report_bytes = args.lotw.read_bytes()
            report_digest = sha256(report_bytes).hexdigest()
            report_header, report_records = parse(report_bytes)
            audit = reconcile(records, hist, report_header, report_records, at, args.band)
            grid_header = GRID_HEADER + ['proof_report_qso']
            evidence_header = EVIDENCE_HEADER + ['lotw_report_qso']
        sheet = summarize(hist)
        nproof = sum(bool(row['proof_source']) for row in sheet)
        summary = (f'{at}  ·  {args.band}\n{len(records)} 条输入  ·  {outside} 条其他地点/波段'
                   f'  ·  {len(pending)} 条排除或待补\n{len(sheet)} 个已联络方格  ·  {nproof} 个有逐格证据'
                   f'  ·  {len(sheet)-nproof} 个待确认\n')
        if args.out.exists():
            raise ValueError('输出目录已存在；请指定新目录')
        with TemporaryDirectory(dir=args.out.parent) as d:
            result = Path(d)/'report'
            result.mkdir()
            csv_file(result,'grids.csv',grid_header,([r[k] for k in grid_header] for r in sheet))
            csv_file(result,'evidence.csv',evidence_header,([r[k] for k in evidence_header] for r in hist))
            csv_file(result,'review.csv',['record','reason'],pending)
            csv_file(result,'paper-template.csv',CARD_HEADER,
                     ([digest,n,g,c,t,'Y' if (n,g) in cards else ''] for n,g,c,t in templates))
            source_info = f'输入 SHA-256  {digest}\n'
            if args.lotw:
                csv_file(result,'reconciliation.csv',AUDIT_COLUMNS,audit)
                source_info += f'LoTW 报告 SHA-256  {report_digest}\n'
            (result/'summary.txt').write_text(summary + source_info,encoding='utf8')
            result.rename(args.out)
        print(summary,end='')
        print(f'已写入 {args.out}')
    except (OSError,ValueError,csv.Error) as e:
        parser.exit(2,f'无法完成：{e}\n')


if __name__ == '__main__':
    main()
