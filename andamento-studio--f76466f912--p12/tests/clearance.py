"""Verify all pairs in each emitted SVG with GEOS, independently of JS distances."""
import ctypes as c
import ctypes.util
import itertools
import json
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

root=Path(__file__).resolve().parents[1]
lib=c.CDLL(ctypes.util.find_library("geos_c"))
def api(name,result,*args):
    fn=getattr(lib,name)
    fn.restype=result
    fn.argtypes=args
    return fn

ptr=c.c_void_p
init=api("GEOS_init_r",ptr)
finish=api("GEOS_finish_r",None,ptr)
reader=api("GEOSWKTReader_create_r",ptr,ptr)
read=api("GEOSWKTReader_read_r",ptr,ptr,ptr,c.c_char_p)
valid=api("GEOSisValid_r",c.c_byte,ptr,ptr)
distance=api("GEOSDistance_r",c.c_int,ptr,ptr,ptr,c.POINTER(c.c_double))
destroy=api("GEOSGeom_destroy_r",None,ptr,ptr)
freereader=api("GEOSWKTReader_destroy_r",None,ptr,ptr)
version=api("GEOSversion",c.c_char_p)().decode()
handle=init()
rd=reader(handle)

def verify_svg(svg):
    shapes=[]
    try:
        for el in ET.fromstring(svg).findall('.//{http://www.w3.org/2000/svg}polygon'):
            points=el.get('points').split()
            closed=', '.join(p.replace(',', ' ') for p in points + points[:1])
            g=read(handle,rd,('POLYGON (('+closed+'))').encode())
            assert g and valid(handle,g)==1,el.get('data-stone')
            shapes.append(g)
        least=float('inf')
        out=c.c_double()
        for a,b in itertools.combinations(shapes,2):
            assert distance(handle,a,b,c.byref(out))
            least=min(out.value,least)
        return len(shapes),least
    finally:
        for g in shapes:destroy(handle,g)

if __name__=='__main__':
    source="""
    import {fresh,layout,svgText} from './geometry.mjs';
    import fs from 'node:fs';
    const saved=JSON.parse(fs.readFileSync('examples/edited-river.json'));
    const jobs=[['river',fresh()],['ridge',fresh(1)],['return',fresh(2)],['review-case',saved]];
    const cross=fresh();cross.points=[[100,100],[350,200],[720,355],[700,115],[440,210],[170,345],[290,200],[580,112]];
    jobs.push(['crossing',cross]);
    for(let i=0;i<5;i++){const s=fresh(i%3);s.pitch=8+i*3.5;s.gap=1+i*.75;s.points[2][1]+=45-i*15;jobs.push(['width-'+i,s]);}
    for(const [label,state] of jobs){for(const repair of [false,true]){
      state.repair=repair;const m=layout(state);
      console.log(JSON.stringify({label,repair,gap:state.gap,reported:m.seams.min.distance,svg:svgText(state,m)}));
    }}
    """
    try:
        print('GEOS',version)
        rows=subprocess.check_output(['node','--input-type=module','-e',source],cwd=root,text=True).splitlines()
        for row in rows:
            d=json.loads(row)
            n,real=verify_svg(d['svg'])
            assert abs(real-d['reported'])<1e-7,(d['label'],real,d['reported'])
            assert real>0 and (not d['repair'] or real>=d['gap']-1e-7),(d['label'],real)
            print(f"{d['label']:12} repair={int(d['repair'])} n={n:3d} pairs={n*(n-1)//2:5d} target={d['gap']:.2f} geos={real:.8f}")
        paths=['edited-river.svg','repaired-river.svg']
        for path in paths:
            n,real=verify_svg((root/'examples'/path).read_text())
            assert (real>=2.1) if path.startswith('repaired') else (abs(real-.17404597)<1e-7)
            print(f"browser file {path} n={n} min={real:.8f}")
    finally:
        freereader(handle,rd);finish(handle)
