"""把转录的 USGS 图 2A 表换算为 SI 单位。stdout 可保存为新的测流簿。"""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description="提取 USGS 英制原表的 SI 输入或英制比较基准")
parser.add_argument("--reference", action="store_true", help="导出纸表上已逐行舍入的面积和流量")
args = parser.parse_args()

factor = Decimal("0.3048")
out = csv.writer(sys.stdout, lineterminator="\n")
if args.reference:
    out.writerow(["vertical_id", "area_ft2", "discharge_ft3_s"])
else:
    out.writerow("vertical_id station_m depth_m method v06_m_s v02_m_s v08_m_s".split())
with Path(__file__).with_name("red_creek_sheet.csv").open() as stream:
    for r in csv.DictReader(stream):
        if args.reference:
            out.writerow(["ft-" + r["station_ft"], r["sheet_area_ft2"], r["sheet_flow_ft3_s"]])
            continue
        def si(field):
            return format(Decimal(r[field]) * factor, 'f') if r[field] else ''
        out.writerow(["ft-" + r["station_ft"], si("station_ft"), si("depth_ft"), r["method"],
                      si("normal_v06_ft_s"), si("v02_ft_s"), si("v08_ft_s")])
