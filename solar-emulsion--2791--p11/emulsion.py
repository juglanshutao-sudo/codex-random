"""日迹底片 / Solar Emulsion. Run with --help for the camera controls."""
import argparse
import calendar
import csv
from datetime import date, timedelta
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

VERSION = '2.0.0'
STEP = 1 / 3  # minutes; exposure samples at interval midpoints
BOTTOM = -15.0
FIELDS = ('date', 'daylight_min', 'camera_min', 'unblocked_min', 'effective_min')


def sun(day, minutes, lat, lon):
    """Geometric solar centre; times in local mean solar minutes, east positive."""
    # Shift to UTC for the orbital phase. Year boundary days use their own length.
    utc = np.asarray(minutes, dtype=float) - 4 * lon
    index = day.timetuple().tm_yday - 1 + (utc / 1440)
    year_days = 365 + calendar.isleap(day.year)
    previous = 365 + calendar.isleap(day.year - 1)
    following = 365 + calendar.isleap(day.year + 1)
    year_phase = np.where(index < 0, (index + previous - .5) / previous,
                          np.where(index >= year_days, (index - year_days - .5) / following,
                                   (index - .5) / year_days))
    g = 2 * np.pi * year_phase
    eq = 229.18 * (.000075 + .001868*np.cos(g) - .032077*np.sin(g)
                   - .014615*np.cos(2*g) - .040849*np.sin(2*g))
    dec = (.006918 - .399912*np.cos(g) + .070257*np.sin(g) - .006758*np.cos(2*g)
           + .000907*np.sin(2*g) - .002697*np.cos(3*g) + .00148*np.sin(3*g))
    h = np.deg2rad((np.asarray(minutes) + eq) / 4 - 180)
    phi = np.deg2rad(lat)
    east = -np.cos(dec) * np.sin(h)
    north = np.cos(phi)*np.sin(dec) - np.sin(phi)*np.cos(dec)*np.cos(h)
    up = np.sin(phi)*np.sin(dec) + np.cos(phi)*np.cos(dec)*np.cos(h)
    return np.rad2deg(np.arctan2(east, north)) % 360, np.rad2deg(np.arctan2(up, np.hypot(east,north)))


def project(az, alt, facing, fov, w, h, top=76):
    delta = (az - facing + 180) % 360 - 180
    x = (delta / fov + .5) * (w-1)
    y = (top - alt) / (top - BOTTOM) * (h-1)
    return x, y, (x >= 0) & (x <= w-1) & (y >= 0) & (y <= h-1)


def season_dates(season, year, lat):
    month = {'spring':3,'summer':6,'autumn':9,'winter':12}[season]
    if lat < 0:
        month = (month + 5) % 12 + 1
    start = date(year, month, 1)
    end = date(year + (month >= 10), (month + 2) % 12 + 1, 1)
    return start, (end-start).days


def rng_for(seed, channel):
    return np.random.default_rng(np.random.SeedSequence([seed,channel]))


def landscape(w, h, top, scene):
    """A single raster mask for both the contact print and direct light occlusion."""
    u = np.linspace(0,1,w)
    ridge = (2.8 + 3.2*np.cos(7*u-.4) + 1.2*np.sin(21*u)
             + .62*np.cos(43*u+.9) + .27*np.sin(95*u) + .17*np.cos(183*u))
    if scene == 'flat':
        ridge.fill(0)
    level = lambda deg: (top - deg) * (h-1)/(top-BOTTOM)
    skyline = np.arange(h)[:,None] >= level(ridge)[None,:]
    if scene != 'harbor':
        return skyline
    img = Image.fromarray(skyline.astype(np.uint8)*255)
    draw = ImageDraw.Draw(img)
    def stroke(points, width):
        draw.line([(round(x*(w-1)),round(level(a))) for x,a in points],fill=255,width=max(1,round(w*width)))
    # Timber piles, crane mast, open lattice jib and suspended block.
    for cx, height, length in [(.205,22,.16),(.845,13,.105)]:
        stroke([(cx,-2),(cx,height)],.004)
        stroke([(cx-.025,-1),(cx,height*.68),(cx+.02,-1)],.002)
        a,b = cx-length*.26, cx+length
        stroke([(a,height*.72),(b,height*1.1),(a,height*.82),(a,height*.72)],.002)
        for t in np.arange(.06,1,.12):
            x = a+(b-a)*t
            stroke([(x,height*(.72+.38*t)),(x+.07*(b-a),height*(.82+.28*(t+.07)))],.001)
        stroke([(a,height*.82),(cx,height),(b,height*1.1)],.0012)
        stroke([(b-.01,height*1.07),(b-.01,height*.53)],.001)
        stroke([(b-.013,height*.52),(b-.007,height*.52)],.003)
    for x in np.linspace(.04,.36,14):
        stroke([(x,-5),(x,1)],.0015)
    stroke([(.035,.4),(.365,.4)],.003)
    return np.asarray(img)>0


def daily_cloud(ordinal, seed, minutes):
    """Cloud field inside a single day; also the unsmoothed V1 reference."""
    rng = rng_for(seed,ordinal)
    veil = rng.uniform(-.3,.95)
    coarse = np.interp(minutes, np.linspace(0,1440,13), rng.normal(0,.43,13))
    fine = np.interp(minutes, np.linspace(0,1440,85), rng.normal(0,.12,85))
    return np.clip((veil + coarse + fine) * 1.55, 0, 1)


def transmission(day, seed, minutes, weather):
    if weather == 'clear':
        return np.ones_like(minutes)
    if weather == 'overcast':
        return np.zeros_like(minutes)
    minutes = np.asarray(minutes, dtype=float)
    ordinal = day.toordinal()
    cloud = daily_cloud(ordinal,seed,minutes)
    # Adjacent days use the same pair of anchors spanning midnight, even when
    # rendered independently. Only the junction's 90 minutes are replaced.
    radius = 45
    for boundary, left_day in [(0,ordinal-1),(1440,ordinal)]:
        inside = np.abs(minutes-boundary) < radius
        if np.any(inside):
            left = daily_cloud(left_day,seed,1440-radius)
            right = daily_cloud(left_day+1,seed,radius)
            cloud[inside] = np.interp(minutes[inside]-boundary,[-radius,radius],[left,right])
    return cloud


def time_grid(day, a, w, h, step, adaptive):
    count = round(1440/step)
    edges = np.linspace(0,1440,count+1)
    centers = (edges[:-1]+edges[1:])/2
    if not adaptive:
        return centers, np.diff(edges)
    # Bound projected travel on each half interval. Use angular differences
    # around the shortest arc so the back of the camera never joins to the front.
    az,alt = sun(day,edges,a.lat,a.lon)
    midaz,midalt = sun(day,centers,a.lat,a.lon)
    displacements = []
    for endaz,endalt in [(az[:-1],alt[:-1]),(az[1:],alt[1:])]:
        dx = ((midaz-endaz+180)%360-180)*(w-1)/a.fov
        dy = (midalt-endalt)*(h-1)/(a.top-BOTTOM)
        displacements.append(np.hypot(dx,dy))
    gap = 2*np.maximum(*displacements)
    # Limit cost for a very narrow FOV. A residual singularity at the exact
    # zenith is inherent in azimuth/altitude coordinates.
    subdivisions = np.clip(np.ceil(gap/.30),1,256).astype(int)
    wholly_below = np.maximum.reduce([alt[:-1],midalt,alt[1:]]) < -.1
    distance = np.abs((midaz-a.facing+180)%360-180)
    half_span = gap*.5*a.fov/(w-1)
    outside = distance-half_span > a.fov/2
    subdivisions[wholly_below | outside] = 1
    widths = np.repeat(np.diff(edges)/subdivisions,subdivisions)
    starts = np.repeat(edges[:-1],subdivisions)
    offsets = np.arange(len(widths)) - np.repeat(np.cumsum(subdivisions)-subdivisions,subdivisions)
    return starts + (offsets+.5)*widths, widths


def collect(a, start, days, mask, step=STEP, adaptive=True):
    h,w = mask.shape
    trace = np.zeros((h,w),dtype=np.float64)
    rows = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        minutes,weights = time_grid(day,a,w,h,step,adaptive)
        az, alt = sun(day,minutes,a.lat,a.lon)
        x,y,inside = project(az,alt,a.facing,a.fov,w,h,a.top)
        lit = alt > 0
        camera = lit & inside
        cx = np.rint(np.clip(x,0,w-1)).astype(int)
        cy = np.rint(np.clip(y,0,h-1)).astype(int)
        seen = camera & ~mask[cy,cx]
        x,y = x[seen],y[seen]
        signal = weights[seen] * transmission(day,a.seed,minutes,a.weather)[seen]
        ix,iy = x.astype(int),y.astype(int)
        fx,fy = x-ix,y-iy
        # Remove blocked destinations and renormalize near silhouette edges.
        kernels = []
        for dx,wx in [(0,1-fx),(1,fx)]:
            for dy,wy in [(0,1-fy),(1,fy)]:
                xx,yy = np.minimum(ix+dx,w-1), np.minimum(iy+dy,h-1)
                kernels.append((xx,yy,wx*wy*(~mask[yy,xx])))
        norm = sum(k[2] for k in kernels)
        for xx,yy,weight in kernels:
            np.add.at(trace,(yy,xx),signal*weight/norm)
        rows.append((day.isoformat(),weights[lit].sum(),weights[camera].sum(),weights[seen].sum(),signal.sum()))
    return trace, rows


def texture(rng,w,h,grid):
    a = rng.uniform(0,255,(grid,max(3,round(w/h*grid)))).astype(np.uint8)
    return (np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC),float)-127.5)/127.5


def develop(trace,mask,seed,scene):
    h,w = mask.shape
    rng = rng_for(seed,0)
    y,x = np.mgrid[0:h,0:w]
    u,v = x/(w-1), y/(h-1)
    mottling = texture(rng,w,h,7)*.6 + texture(rng,w,h,24)*.22 + texture(rng,w,h,70)*.08
    edge = np.minimum(np.minimum(u,1-u)*1.55,np.minimum(v,1-v))
    # Cyanotype-like mineral wash with warm uneven contact at the rim.
    fog = np.exp(-((v-.73)/.24)**2) * (.68 + .22*np.cos(5*u-2))
    cyan = .35 + .34*(1-v) + .14*np.sin(4*u+2*v) + .16*mottling
    vignette = .48 + .52*(1-np.exp(-np.maximum(edge,0)/.082))
    sky = np.stack([15+65*fog+20*mottling, 46+74*cyan+34*fog, 56+64*cyan+14*fog],axis=2)
    floor = np.stack([24+14*fog+8*mottling,39+17*fog+13*mottling,42+19*fog+10*mottling],axis=2)
    base = np.where(mask[:,:,None],floor,sky)*vignette[:,:,None]
    oxidation = np.exp(-edge/(.020+.009*(mottling+1))) * (.32 + .16*mottling)
    base += oxidation[:,:,None]*np.array([139,63,20])
    # The line raster is in effective minutes/pixel. Scale by output resolution
    # so a scan of a single slowly moving point retains similar print density.
    signal = trace*w/1000
    density = (1-np.exp(-signal*.97))**.88
    warm = np.stack([252-7*v, 199+31*density-19*v, 138+51*density-22*v],axis=2)
    rgb = base*(1-density[:,:,None]) + warm*density[:,:,None]
    grain = rng.normal(0,2.5,(h,w)) + texture(rng,w,h,130)*1.6
    rgb += grain[:,:,None] + rng.normal(0,.8,(h,w,3))
    # Fine emulsion abrasions stay in the print domain only.
    for _ in range(11):
        xx = rng.integers(w)
        yy = rng.integers(h)
        length = rng.integers(max(2,h//32),max(3,h//4))
        rgb[yy:min(h,yy+length),xx] += rng.uniform(3,10)
    return Image.fromarray(np.uint8(np.clip(rgb,0,255)))


def main():
    p = argparse.ArgumentParser(description='日迹底片 · Print a seeded solargraph contact pair.')
    p.add_argument('--lat',type=float,default=51.45)
    p.add_argument('--lon',type=float,default=-2.59)
    group = p.add_mutually_exclusive_group()
    group.add_argument('--start',type=date.fromisoformat,help='first local mean solar date YYYY-MM-DD')
    group.add_argument('--season',choices=['spring','summer','autumn','winter'])
    p.add_argument('--year',type=int,default=2025,help='year the season starts')
    p.add_argument('--days',type=int,help='1..366; overrides length of season')
    p.add_argument('--seed',type=int,default=71)
    p.add_argument('--facing',type=float,help='degrees clockwise from north; default faces equator')
    p.add_argument('--fov',type=float,default=214.0,help='horizontal field in degrees')
    p.add_argument('--top',type=float,default=76.0,help='upper altitude of frame, degrees')
    p.add_argument('--width',type=int,default=1200,help='320..2400 px, height is 0.64 × width')
    p.add_argument('--scene',choices=['harbor','ridge','flat'],default='harbor')
    p.add_argument('--weather',choices=['seeded','clear','overcast'],default='seeded')
    p.add_argument('--output',type=Path,required=True,help='new or empty output directory')
    a = p.parse_args()
    if a.facing is None:
        a.facing = 180.0 if a.lat >= 0 else 0.0
    if not (-90 <= a.lat <= 90 and -180 <= a.lon <= 180 and 0 <= a.facing <= 360
            and 1 <= a.fov <= 360 and 5 <= a.top <= 90 and 320 <= a.width <= 2400
            and 1 <= a.year <= 9998 and 0 <= a.seed <= 2**64-1):
        p.error('coordinates, camera parameters, year, width or seed outside supported bounds')
    if a.start:
        start,days = a.start, 90
    else:
        start,days = season_dates(a.season or 'spring',a.year,a.lat)
    if a.days is not None:
        days = a.days
    if not 1 <= days <= 366 or start.toordinal() + days-1 > date.max.toordinal():
        p.error('date range outside supported bounds (1..366 days)')
    if a.output.exists() and (not a.output.is_dir() or any(a.output.iterdir())):
        p.error('output must be a new or empty directory')
    h = round(.64*a.width)
    mask = landscape(a.width,h,a.top,a.scene)
    trace,rows = collect(a,start,days,mask)
    pos = develop(trace,mask,a.seed,a.scene)
    a.output.mkdir(parents=True,exist_ok=True)
    pos.save(a.output/'positive.png')
    Image.fromarray(255-np.asarray(pos)).save(a.output/'negative.png')
    np.savez_compressed(a.output/'exposure.npz',minutes=trace.astype('float32'),occluded=mask)
    with (a.output/'daily.csv').open('w',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        writer.writerows((r[0],*(f'{v:.8f}' for v in r[1:])) for r in rows)
    recipe = {k:v for k,v in vars(a).items() if k not in ('output','start','days','season','year')}
    recipe.update(version=VERSION,start=start.isoformat(),days=days,max_step_seconds=round(STEP*60),target_step_px=.30,bottom=BOTTOM)
    (a.output/'recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
    print(f'{days} days | {a.width} × {h} | {trace.sum():.3f} effective minutes | {a.output}')


if __name__ == '__main__':
    main()
