#!/usr/bin/env python3
"""Compare service and civil dates from a local GTFS schedule ZIP."""
import argparse
import csv
from datetime import date
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile

from gtfs import read_feed
from report import calendar_drivers, compare, counters, interval, METRICS


def print_range(pair):
    return str(pair[0]) if pair[0]==pair[1] else f'{pair[0]}..{pair[1]}'


def render(data,ledger,form,out,feed):
    a,b=data['days']
    if form=='json':
        json.dump(data,out,ensure_ascii=False,indent=2,sort_keys=True)
        out.write('\n')
        return
    if form=='drivers':
        fields = ['service_day','route_id','service_id','decision','weekly_active','effective_active']
        fields += [prefix+'_'+k for prefix in ('weekly','effective') for k in ('scheduled','headway_min','headway_max')]
        fields += ['override_delta_low','override_delta_high']
        writer = csv.DictWriter(out,fields,lineterminator='\n')
        writer.writeheader()
        for day in dict.fromkeys([a['date'],b['date']]):
            writer.writerows(calendar_drivers(feed,date.fromisoformat(day),data['selected_route']))
        return
    if form=='ledger':
        fields=['report_day','service_day','route_id','service_id','calendar_rule','trip_id','kind',
                'start','end_exclusive','headway_secs','local_first','local_last']
        fields += [k+'_'+side for k in METRICS for side in ('low','high')]
        writer=csv.DictWriter(out,fields,lineterminator='\n')
        writer.writeheader()
        writer.writerows(ledger)
        return
    if form=='csv':
        fields=['route_id','route_name','date_a','date_b']
        fields += [f'{k}_{suffix}' for k in METRICS for suffix in
                   ('a_scheduled','a_headway_min','a_headway_max','b_scheduled','b_headway_min','b_headway_max','delta_low','delta_high')]
        writer=csv.DictWriter(out,fields,lineterminator='\n')
        writer.writeheader()
        zero=counters()
        for route,r in data['routes'].items():
            row=dict(route_id=route,route_name=r['name'],date_a=a['date'],date_b=b['date'])
            for k in METRICS:
                for prefix,day in [('a',a),('b',b)]:
                    for metric,value in day['routes'].get(route,zero)[k].items():
                        row[f'{k}_{prefix}_{metric}']=value
                row[k+'_delta_low'],row[k+'_delta_high']=r['change'][k]
            writer.writerow(row)
        return
    print('SERVICE ALMANAC  |  '+', '.join(data['agency'])+'  |  '+data['timezone'],file=out)
    print(f"{a['date']} → {b['date']}    (change = B minus A)",file=out)
    print(f"Coverage: A {a['coverage']}; B {b['coverage']}.",file=out)
    names=['Service-day starts','At GTFS 24:00 or later','Civil-day starts','From other service days','On other civil dates']
    print(f"\n{'Network origins':<26}{'A':>12}{'B':>12}{'Change':>14}",file=out)
    for k,label in zip(METRICS,names):
        print(f"{label:<26}{print_range(interval(a['network'][k])):>12}{print_range(interval(b['network'][k])):>12}{print_range(data['change'][k]):>14}",file=out)
    print(f"Routes with service origins: {print_range(a['service_routes_range'])} → {print_range(b['service_routes_range'])}",file=out)
    print('\nCalendar decisions (feed service IDs)',file=out)
    for d in (a,b):
        print(d['date']+'  '+(', '.join(f'{key} [{value}]' for key,value in d['calendar'].items()) or '(none)'),file=out)
    print(f"\n{'Route ID':<18} {'Service Δ':>12} {'Civil Δ':>12}  Route name",file=out)
    for key,r in data['routes'].items():
        print(f"{key:<18} {print_range(r['change']['service']):>12} {print_range(r['change']['civil']):>12}  {r['name']}",file=out)
    if any(count['headway_max'] for day in data['days'] for count in day['network'].values()):
        print('\nRange = scheduled plus nominal headway phase bounds. See JSON/CSV for the split.',file=out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('feed',type=Path,help='local static GTFS ZIP')
    parser.add_argument('date_a',type=date.fromisoformat,metavar='DATE_A',help='baseline date, YYYY-MM-DD')
    parser.add_argument('date_b',type=date.fromisoformat,metavar='DATE_B',help='comparison date, YYYY-MM-DD')
    parser.add_argument('--route',help='filter using exact GTFS route_id; see IDs in the default table')
    parser.add_argument('--format',choices=['text','json','csv','ledger','drivers'],default='text')
    parser.add_argument('--output',type=Path,help='save a complete report atomically (default: stdout)')
    args=parser.parse_args()
    tmp=None
    try:
        if args.output and args.feed.resolve()==args.output.resolve():
            raise ValueError('output must differ from input feed')
        feed=read_feed(args.feed)
        data,ledger=compare(feed,args.date_a,args.date_b,args.route,with_ledger=args.format=='ledger')
        if args.output:
            with NamedTemporaryFile(mode='w',encoding='utf-8',newline='',dir=args.output.parent,delete=False) as f:
                tmp=Path(f.name)
                render(data,ledger,args.format,f,feed)
            os.replace(tmp,args.output)
        else:
            render(data,ledger,args.format,sys.stdout,feed)
    except BrokenPipeError:
        return 0
    except (OSError, BadZipFile, ValueError, csv.Error, OverflowError, RuntimeError) as exc:
        print('service-almanac: '+str(exc),file=sys.stderr)
        return 2
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
