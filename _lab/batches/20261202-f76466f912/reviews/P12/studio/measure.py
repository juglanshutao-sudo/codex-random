"""Read an exported mosaic with the independent GEOS kernel and test its geometry."""
from ctypes import CDLL, c_void_p as ptr, c_char_p, c_double, c_byte, POINTER, byref
from ctypes.util import find_library
import sys
import xml.etree.ElementTree as ET
g=CDLL(find_library('geos_c'))
def bind(name,params,result):
 fn=getattr(g,name);fn.argtypes=params;fn.restype=result;return fn
bind('initGEOS',[ptr,ptr],None)(None,None)
wkt=bind('GEOSGeomFromWKT',[c_char_p],ptr)
ok=bind('GEOSisValid',[ptr],c_byte)
distance=bind('GEOSDistance',[ptr,ptr,POINTER(c_double)],c_byte)
relate=bind('GEOSRelatePattern',[ptr,ptr,c_char_p],c_byte)
ver=bind('GEOSversion',[],c_char_p)().decode()
for path in sys.argv[1:]:
 elems=[]
 for p in ET.parse(path).getroot().iter('{http://www.w3.org/2000/svg}polygon'):
  points=p.get('points').split(); key=p.get('data-stone')
  if not key:continue
  coords=[s.replace(',',' ') for s in points]
  geom=wkt(('POLYGON(('+','.join(coords+coords[:1])+'))').encode());assert ok(geom),key
  elems.append((key,geom))
 d=c_double();intersections=0;best=(1e9,None,None)
 for i,(a,ga) in enumerate(elems):
  for b,gb in elems[:i]:
   assert distance(ga,gb,byref(d))
   if d.value<best[0]:best=(d.value,a,b)
   if d.value==0:intersections+=int(relate(ga,gb,b'T********'))
 print(path.split('/')[-1], 'GEOS',ver,'valid',len(elems),'interior overlaps',intersections,'closest',best)
