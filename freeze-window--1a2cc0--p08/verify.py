"""Exercise the public CLI with real Madison observations and hand-built seasons."""
import calendar
import csv
import os
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT/"examples"/"madison-2000-2024.csv"
DEMO = ROOT/"examples"/"madison-window"


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def cli(source, dest, *args, ok=True):
    cmd = [sys.executable, str(ROOT/"freeze.py"),str(source),str(dest),*args]
    result = subprocess.run(cmd,capture_output=True,text=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1"))
    assert result.returncode == (0 if ok else 2), (cmd,result.stdout,result.stderr)
    return result


def main():
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        product = home/"madison"
        cli(SOURCE,product)
        for file in DEMO.iterdir():
            assert file.read_bytes() == (product/file.name).read_bytes()
        annual = read(product/"years.csv")
        summary = read(product/"summary.csv")[0]
        assert (summary["clear"],summary["freeze"],summary["unknown"]) == ("20","5","0")
        assert [r["year"] for r in annual if r["window_status"]=="freeze"] == ["2002","2003","2007","2012","2016"]
        assert (annual[2]["observed_last_spring"],annual[2]["observed_first_autumn"],annual[2]["freeze_free_days"]) == ("2002-05-21","2002-10-07","138")
        assert len(read(product/"daily.csv")) == 9132
        assert ElementTree.parse(product/"calendar.svg").getroot().tag.endswith("svg")
        cli(SOURCE,home/"long","--start","05-01","--end","10-10")
        assert read(home/"long"/"summary.csv")[0]["clear"] == "6"
        print("Madison: 25 annual rows, 9132 daily rows, 20/25 clear; longer window 6/25. All five exports reproduce.")
        src = home/"hand.csv"
        with src.open("w",newline="") as stream:
            w = csv.writer(stream)
            w.writerow(["station","date","tmin_c","qflag"])
            for y in (2020,2021,2022,2024):
                for i in range(365+calendar.isleap(y)):
                    d = date(y,1,1)+timedelta(days=i)
                    key = str(d)
                    if key in ("2021-01-02", "2022-05-03", "2024-05-03"): continue
                    value,flag = {
                        "2021-05-02":("0",""),"2021-10-01":("-1",""),
                        "2022-05-02":("-2",""),"2022-09-22":("-1",""),
                        "2024-05-02":("-9","S"),"2024-10-05":("-1",""),
                    }.get(key,("7",""))
                    w.writerow(["TEST",d,value,flag])
        cli(src,home/"hand","--start","05-02","--end","05-03")
        years = read(home/"hand"/"years.csv")
        assert [r["window_status"] for r in years]==["clear","freeze","freeze","unknown","unknown"]
        assert years[0]["freeze_free_days"]=="366" and years[0]["spring_status"]==years[0]["autumn_status"]=="none"
        assert years[1]["spring_status"]=="confirmed" and years[1]["first_window_freeze"]=="2021-05-02"
        assert int(years[1]["freeze_free_days"])==(date(2021,10,1)-date(2021,5,2)).days-1
        assert years[2]["spring_status"]=="unknown" and years[2]["observed_last_spring"]=="2022-05-02" and not years[2]["freeze_free_days"]
        assert years[3]["valid_days"]=="0" and years[3]["window_unknown"]=="2"
        assert years[-1]["autumn_status"]=="confirmed" and years[-1]["first_window_gap"]=="2024-05-02"
        cli(home/"hand"/"daily.csv",home/"reimport","--start","05-02","--end","05-03")
        for f in (home/"hand").iterdir():
            assert f.read_bytes()==(home/"reimport"/f.name).read_bytes()
        print("Evidence CSV round-trip preserves station, absent dates, missing values and quality-flagged observations.")
        stat = read(home/"hand"/"summary.csv")[0]
        assert (stat["decided"],stat["clear_fraction_min_applicable"],stat["clear_fraction_max_applicable"])==("3","0.2","0.6")
        print("Hand seasons: all-warm leap year 366; equality freezes; irrelevant gap before last freeze; gap after it; frozen window despite missing day; absent year and flagged cold input stay unknown.")
        cli(src,home/"leap","--start","02-29","--end","02-29","--threshold","7")
        leap = read(home/"leap"/"summary.csv")[0]
        assert (leap["applicable"],leap["not_applicable"],leap["freeze"])==("2","3","2")
        cli(src,home/"noleap","--start","02-29","--end","02-29","--from-year","2021","--to-year","2021")
        assert not read(home/"noleap"/"summary.csv")[0]["clear_fraction_decided"]
        print("Feb 29: 2 applicable leap years; 3 common years excluded. Empty denominator emits a blank fraction.")
        dly = home/"hand.dly"
        slots = ["   -1  0","-9999   ","   -5 S0"] + ["   25  0"]*28
        dly.write_text("USW00000001202402TMIN"+"".join(slots)+"\n")
        cli(dly,home/"raw","--start","02-01","--end","02-03","--threshold","-0.1")
        feb = read(home/"raw"/"daily.csv")[31:60]
        cli(home/"raw"/"daily.csv",home/"repeat-raw","--start","02-01","--end","02-03","--threshold","-0.1")
        assert (home/"raw"/"daily.csv").read_bytes()==(home/"repeat-raw"/"daily.csv").read_bytes()
        assert len(feb)==29 and [x["quality"] for x in feb[:3]]==["valid","missing_value","flagged"]
        assert [x["day_state"] for x in feb[:3]]==["freeze","unknown","unknown"]
        assert feb[-1]["date"]=="2024-02-29"
        print("Fixed width: 0.1°C value scaling, quality slot and -9999 parsed; non-calendar padding ignored.")
        cli(src,product,ok=False)
        assert (product/"summary.csv").read_bytes()==(DEMO/"summary.csv").read_bytes()
        for options in [("--threshold","NaN"),("--start","03-04","--end","03-01"),("--start","04-31")]:
            cli(src,home/"bad",*options,ok=False)
        with src.open("a") as stream:
            stream.write("TEST,2020-01-01,2,\n")
        cli(src,home/"bad",ok=False)
        assert not (home/"bad").exists()
        print("Duplicate station-day, non-finite threshold, invalid dates, reversed window and existing output are rejected.")

if __name__=="__main__":
    main()
