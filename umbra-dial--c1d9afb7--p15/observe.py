"""Date-specific apparent solar time and a writable field sheet."""
import csv
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from math import asin, atan2, ceil, cos, degrees, isfinite, radians, sin
import re

from dial import PAGES
from drawing import Sheet, TEAL, LIGHT, INK, FAINT

J2000 = datetime(2000, 1, 1, 12)


def ephemeris(utc):
    """USNO approximate Sun coordinates; EoT = apparent minus mean, in minutes."""
    days = (utc-J2000).total_seconds()/86400
    anomaly = radians((357.529 + .98560028*days) % 360)
    mean_lon = (280.459 + .98564736*days) % 360
    lon = radians(mean_lon + 1.915*sin(anomaly) + .020*sin(2*anomaly))
    tilt = radians(23.439 - .00000036*days)
    ra = degrees(atan2(cos(tilt)*sin(lon), cos(lon)))
    dec = asin(sin(tilt)*sin(lon))
    eot = 4*((mean_lon-ra+180) % 360-180)
    return eot, dec


def offset_string(value):
    sign = "+" if value>=0 else "-"
    h,m = divmod(abs(value),60)
    return f"{sign}{h:02d}:{m:02d}"


def hhmm(minutes):
    h,m=divmod(int(minutes),60)
    return f"{h:02d}:{m:02d}"


@dataclass(frozen=True)
class Reading:
    clock: float
    apparent: float
    eot: float
    altitude: float

    @property
    def dial(self):
        return hhmm(round(self.apparent) % 1440)

    @property
    def day_shift(self):
        return round(self.apparent) // 1440

    @property
    def status(self):
        if self.altitude <= 0:
            return "Below horizon"
        if not 360 <= self.apparent % 1440 <= 1080:
            return "Off dial"
        return "On dial"


@dataclass(frozen=True)
class Session:
    day: date
    latitude: float
    longitude: float
    offset: int

    @classmethod
    def from_args(cls, day, latitude, longitude, offset):
        params=(day, longitude, offset)
        if all(p is None for p in params):
            return None
        if any(p is None for p in params):
            raise ValueError("field log needs --date, --longitude and --utc-offset together")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day):
            raise ValueError("--date must have form YYYY-MM-DD")
        local_day = date.fromisoformat(day)
        if not 1800 <= local_day.year <= 2200:
            raise ValueError("field log date must be in 1800 through 2200")
        if not isfinite(longitude) or abs(longitude)>180:
            raise ValueError("longitude must be finite, from -180 (west) to +180 (east)")
        match = re.fullmatch(r"([+-])(\d{2}):([0-5]\d)",offset)
        if not match:
            raise ValueError("UTC offset must have a signed HH:MM form, for example +05:30")
        sign,h,m=match.groups()
        minutes = (int(h)*60+int(m)) * (1 if sign=="+" else -1)
        if not -12*60 <= minutes <= 14*60:
            raise ValueError("UTC offset must be from -12:00 to +14:00")
        return cls(local_day,latitude,longitude,minutes)

    @property
    def longitude_correction(self):
        return 4*self.longitude-self.offset

    def read(self, clock_minutes):
        utc = datetime.combine(self.day,time())+timedelta(minutes=clock_minutes-self.offset)
        eot, dec = ephemeris(utc)
        apparent = clock_minutes+self.longitude_correction+eot
        angle = radians((apparent % 1440 -720)/4)
        lat = radians(self.latitude)
        altitude = degrees(asin(max(-1,min(1,sin(lat)*sin(dec)+cos(lat)*cos(dec)*cos(angle)))))
        return Reading(clock_minutes,apparent,eot,altitude)

    def transits(self):
        """Solve for all apparent noons in this local civil day, including dateline offsets."""
        first,last = self.read(0).apparent,self.read(1440).apparent
        target = 720+1440*ceil((first-720)/1440)
        events = []
        while target<last:
            lo,hi=0.,1440.
            for _ in range(34):
                mid=(lo+hi)/2
                if self.read(mid).apparent < target:
                    lo=mid
                else:
                    hi=mid
            events.append(self.read((lo+hi)/2))
            target+=1440
        return events

    def readings(self):
        return [self.read(m) for m in range(360,1081,120)]


def save_csv(session,path):
    with path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["civil_date","civil_time","utc_offset","latitude_deg_n","longitude_deg_e",
                         "predicted_solar_date","predicted_solar_time","equation_of_time_min",
                         "altitude_geom_deg","status","observed_solar_time","notes"])
        for r in session.readings():
            writer.writerow([session.day,hhmm(r.clock),offset_string(session.offset),
                             session.latitude,session.longitude,session.day+timedelta(days=r.day_shift),
                             r.dial,f"{r.eot:.4f}",f"{r.altitude:.3f}",r.status,"",""])


def field_sheet(spec,session):
    s=Sheet(*PAGES[spec.paper])
    w=s.w
    s.line(13,14,w-13,14,ink=TEAL,width=.55)
    s.text(13,21,"UMBRA  /  FIELD INSTRUMENTS",2.9,"bold",TEAL)
    s.text(w-13,21,"OBSERVATION SHEET",2.9,"mono",INK,"end")
    s.text(13,35,"Solar observation log",9.4,"serif")
    s.text(w-13,35,session.day.isoformat(),4.3,"mono",TEAL,"end")
    s.line(13,41,w-13,41,ink=LIGHT)
    coords=f"{spec.lat_label}    /    {abs(session.longitude):g}° {'E' if session.longitude>=0 else 'W'}"
    s.text(13,50,coords,4.25,"bold")
    s.text(w-13,50,"CLOCK   UTC"+offset_string(session.offset),3.4,"mono",TEAL,"end")
    s.text(13,58,"Use the stated local clock offset, including daylight saving if observed on this date.",3.45)
    transit=session.transits()
    boxed=[(13,64),(w-13,64),(w-13,91),(13,91)]
    s.path(boxed,ink=None,fill=FAINT,closed=True)
    s.text(17,72,"SOLAR NOON  /  LOCAL CLOCK",2.8,"bold",TEAL)
    clocks=" / ".join(hhmm(round(v.clock) % 1440) + (" (+1d)" if round(v.clock)==1440 else "")
                      for v in transit) or "Outside this date"
    s.text(17,85,clocks,7.1,"serif")
    noon=session.read(720)
    s.text(w-17,74,f"Longitude / zone  {session.longitude_correction:+.2f} min",3.25,"mono",anchor="end")
    s.text(w-17,82,f"EoT at 12:00 clock  {noon.eot:+.2f} min",3.25,"mono",anchor="end")
    s.text(13,104,"Record the shadow",6.2,"serif")
    s.text(13,111,"At a listed clock time, extend the shadow to the rim and enter the solar time you read.",3.45)
    cols=[13,40,74,99,139]
    for x,text in zip(cols,["CLOCK","SOLAR*","ALT.","VISIBILITY","MY READING"]):
        s.text(x,122,text,2.85,"bold",TEAL)
    for j,r in enumerate(session.readings()):
        y=132+j*10
        s.line(13,y-6,w-13,y-6,ink=LIGHT)
        day=f" ({r.day_shift:+d}d)" if r.day_shift else ""
        values=[hhmm(r.clock),r.dial+day,f"{r.altitude:.1f}°",r.status]
        for x,value in zip(cols,values):
            s.text(x,y,value,3.6,"body")
        if r.status=="On dial":
            s.line(cols[-1],y+1,w-15,y+1,ink=INK,width=.22)
    s.text(13,203,"* Apparent solar time. Day offsets refer to the sheet date. Altitude uses the Sun's centre.",3.13)
    s.text(13,209,"Below horizon = no direct Sun. Off dial = daylight outside the marked 06:00-18:00.",3.13)
    s.text(13,222,"Converting your reading",5.6,"serif")
    s.text(13,230,"Solar minutes = clock minutes + (4 × east longitude - UTC offset in minutes) + EoT.",3.45)
    s.text(13,236,"For a clock estimate, subtract both corrections from the reading; wrap at midnight.",3.45)
    s.text(13,242,"EoT is apparent minus mean solar time and changes during the day. Predictions round to 1 min.",3.1)
    s.line(13,s.h-25,w-13,s.h-25,ink=LIGHT)
    s.text(13,s.h-18,"SITE / WEATHER",2.9,"bold",TEAL)
    s.line(47,s.h-17,w-13,s.h-17,ink=INK,width=.22)
    return s
