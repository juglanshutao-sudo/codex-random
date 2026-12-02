"""End-to-end clock, transits, visibility and physical output checks with external fixtures."""
import calendar
import csv
from datetime import date, datetime, timedelta
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

import fitz
from verify import ROOT, PT, cli
sys.path.insert(0,str(ROOT))
from observe import Session, offset_string


def noaa_approx(row,lat,lon,offset):
    clock=datetime.fromisoformat(row["civil_date"]+"T"+row["civil_time"])
    utc=clock-timedelta(minutes=offset)
    days=366 if calendar.isleap(utc.year) else 365
    gamma=2*math.pi/days*(utc.timetuple().tm_yday-1+(utc.hour+utc.minute/60-12)/24)
    cs=lambda n: math.cos(n*gamma)
    sn=lambda n: math.sin(n*gamma)
    eot=229.18*(.000075+.001868*cs(1)-.032077*sn(1)-.014615*cs(2)-.040849*sn(2))
    dec=.006918-.399912*cs(1)+.070257*sn(1)-.006758*cs(2)+.000907*sn(2)-.002697*cs(3)+.00148*sn(3)
    expected=clock.hour*60+clock.minute+4*lon-offset+eot
    h=math.radians((expected/4)-180)
    phi=math.radians(lat)
    alt=math.degrees(math.asin(math.sin(phi)*math.sin(dec)+math.cos(phi)*math.cos(dec)*math.cos(h)))
    return expected,alt


def mins(s):
    h,m=map(int,s.split(":"))
    return h*60+m


def check():
    fixtures=json.loads((ROOT/"evidence/v3/usno-transits.json").read_text())
    summary=[]
    with TemporaryDirectory() as tmp:
        base=Path(tmp)
        for c in fixtures:
            name=c["name"]
            day=c["date"]
            lat,lon,offset=c["latitude"],c["longitude"],round(c["offset"]*60)
            out=base/name
            args=["--latitude",lat,"--longitude",lon,"--date",day,"--utc-offset="+offset_string(offset)]
            if name=="oxford":
                args.extend(["--radius",81,"--style",62])
            cli(*args,"--out",out)
            assert len(fitz.open(out/"field-plates.pdf"))==2
            if name=="oxford":
                for f in (ROOT/"examples/oxford").glob("observation.*"):
                    assert f.read_bytes()==(out/f.name).read_bytes(),f
            with fitz.open(out/"observation.pdf") as doc:
                assert len(doc)==1
                p=doc[0]
                text=p.get_text()
                for word in p.get_text("words"):
                    assert 7*PT<=word[0]<word[2]<=p.rect.width-7*PT
                    assert 7*PT<=word[1]<word[3]<=p.rect.height-7*PT
            given_date=date.fromisoformat(day)
            site=Session(given_date,lat,lon,offset)
            noon=site.transits()
            ref=next((e["time"] for e in c["sundata"] if e["phen"]=="Upper Transit"),None)
            assert len(noon)==1
            error=None
            if ref:
                error=abs(noon[0].clock-mins(ref))
                assert error<.8,(name,ref,noon[0])
            else:
                assert name=="polar-night"
                assert noon[0].altitude<0
            assert abs(noon[0].apparent % 1440-720)<1e-6
            rows=list(csv.DictReader((out/"observation.csv").open()))
            assert len(rows)==7 and all(r["observed_solar_time"]==r["notes"]=="" for r in rows)
            errors=[]
            alt_errors=[]
            for row in rows:
                expected,alt=noaa_approx(row,lat,lon,offset)
                solar_date=date.fromisoformat(row["predicted_solar_date"])
                value=mins(row["predicted_solar_time"])+(solar_date-given_date).days*1440
                errors.append(abs(value-expected))
                alt_errors.append(abs(float(row["altitude_geom_deg"])-alt))
                assert row["status"] in text
                assert row["predicted_solar_time"] in text
                # Reconstruct the fixed-offset sign using exactly the terms exported in CSV.
                assert abs(mins(row["civil_time"])+4*lon-offset+float(row["equation_of_time_min"])-value)<.501
            assert max(errors)<2.2 and max(alt_errors)<1.1,(name,errors,alt_errors)
            if name=="chatham":
                assert all(r["predicted_solar_date"]<day for r in rows) and "(-1d)" in text
            if name=="polar-night":
                assert {r["status"] for r in rows}=={"Below horizon"}
            if name=="oxford":
                assert rows[0]["status"]=="Off dial" and rows[2]["status"]=="On dial"
                shifted=Session(given_date,lat,lon,offset-60)
                assert abs(noon[0].clock-shifted.transits()[0].clock-60)<1e-6
            summary.append(dict(case=name,usno_upper_transit=ref,model_minutes_from_midnight=round(noon[0].clock,3),
                                absolute_transit_error_min=round(error,3) if error is not None else None,
                                max_noaa_solar_minutes=round(max(errors),3),
                                max_noaa_altitude_degrees=round(max(alt_errors),3)))
        incomplete=["--latitude","51","--date","2026-04-01","--out",base/"invalid"]
        cli(*incomplete,success=False)
        invalid=[("--date","2023-02-29"),("--date","20260401"),("--date","1750-01-01"),
                 ("--longitude","nan"),("--longitude","181"),("--utc-offset","+14:01"),
                 ("--utc-offset","-12:01"),("--utc-offset","+05:60"),("--utc-offset","UTC")]
        for flag,bad in invalid:
            cli("--latitude",51,"--date","2026-04-01","--longitude",0,"--utc-offset=+00:00",
                f"{flag}={bad}","--out",base/"invalid",success=False)
        assert not (base/"invalid").exists()
        cli("--latitude",51,"--date","2026-04-01","--longitude",0,"--utc-offset=+00:00",
            "--svg-only","--out",base/"svg",no_site=True)
        assert {p.suffix for p in (base/"svg").iterdir()}=={".svg",".csv"}
        assert ET.parse(base/"svg/observation.svg").getroot().get("width")=="210mm"
    print(json.dumps(dict(cases=summary,validated_csv_rows=42,invalid_arguments=10,
                          effective_dst_hour_verified=True,dateline_rollover_verified=True,
                          stdlib_svg_csv=True),indent=2))


if __name__=="__main__":
    check()
