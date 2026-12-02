"""Independent arithmetic on the actual downloaded SVG (mm)."""
from math import hypot, sqrt
from pathlib import Path
from xml.etree import ElementTree as ET
import re

base=Path(__file__).resolve().parent.parent
svg=ET.parse(base/'evidence/print-A4.svg').getroot()
ns={'s':'http://www.w3.org/2000/svg'}
parents={child:node for node in svg.iter() for child in node}
near=lambda a,b: hypot(a[0]-b[0],a[1]-b[1])<.0001
expect={'A':['F2','R4','R5','F7','F8','F1'],
        'B':['R2','R9','R8','F6','F5','R3'],
        'C':['F9','R7','R6','F4','F3','F10']}
H=40*sqrt(3)/2
assert (svg.get('width'),svg.get('height'))==('297mm','210mm')
sides=svg.findall('s:g/s:g',ns)
assert len(sides)==2
pos=[list(map(float,re.findall(r'[-+\d.]+',n.get('transform')))) for n in sides]
assert pos[0][0]==pos[1][0] and abs(pos[1][1]-pos[0][1]-H)<1e-6
sources={}
for side,node in zip(('F','R'),sides):
    for e in node.findall('s:g',ns):
        clip=e.find('s:defs/s:clipPath',ns)
        num=int(re.search(r'\d+$',clip.get('id')).group())
        a,b,c,d,tx,ty=map(float,e.get('transform')[7:-1].split())
        assert abs(a*d-b*c-.16)<1e-5,'chiral print'
        # These coordinates are the three vertices in the artwork, not the crease layer.
        printed=[(a*x+c*y+tx,b*x+d*y+ty) for x,y in [(50,0),(100,86.60254),(0,86.60254)]]
        raw=[(x,H-y if side=='R' else y) for x,y in printed]
        leaf=[(k*20,0 if k%2 else H) for k in range(num-1,num+2)]
        assert all(any(near(p,v) for v in leaf) for p in raw),'registration'
        sources[side+str(num)]=raw
    # Proof labels must refer to the correct physical leaf, in strip order.
    texts=[n.text for n in node.findall('s:text',ns)]
    for leaf,label in enumerate(texts,1):
        if label=='GLUE':assert side=='R' and leaf in (1,10)
        else:assert expect[label[0]][int(label[1])-1]==side+str(leaf)
assert len(sources)==18
# Independent reflection using complex arithmetic. At the end of a flat fold,
# every motif apex must meet the same center and adjacent outer vertices must touch.
def project(p,leaf,hinges,bottom):
    z=complex(*p)
    for j in reversed(hinges):
        if leaf<=j:continue
        a=complex(j*20,0 if j%2 else H)
        b=complex((j+1)*20,0 if (j+1)%2 else H)
        z=a+(b-a)*((z-a)/(b-a)).conjugate()
    return complex(-z.real,z.imag) if bottom else z
for face,slots in expect.items():
    tris=[[project(p,int(k[1:]),[1,4,7] if face=='C' else [3,6,9],face!='A')
           for p in sources[k]] for k in slots]
    assert all(abs(t[0]-tris[0][0])<1e-5 for t in tris),face
    assert all(abs(t[2]-tris[(i+1)%6][1])<1e-5 for i,t in enumerate(tris)),face
print('A4 physical dimensions, two aligned print rows, 18 unique proof labels, unmirrored motifs, all 18 printed apexes and 18 perimeter joins verified.')
# The exported intermediate diagrams must match independently projected leaves.
for stage,hinges,next_joint in [(1,[3],6),(2,[3,6],9)]:
    panel=svg.find(f'.//s:svg[@data-stage="{stage}"]',ns)
    triangles=[]
    for n in range(1,11):
        triangles.append([project((k*20,0 if k%2 else H),n,hinges,False) for k in range(n-1,n+2)])
    pts=sum(triangles,[])
    left,right=min(p.real for p in pts),max(p.real for p in pts)
    top,bottom=min(p.imag for p in pts),max(p.imag for p in pts)
    scale=min(108/(right-left),62/(bottom-top))
    def to_frame(z):
        return 60+35j+(z-complex((left+right)/2,(top+bottom)/2))*scale
    for n in range(1,11):
        printed=panel.find(f's:g[@data-leaf="{n}"]/s:polygon',ns).get('points')
        xy=[complex(*map(float,p.split(','))) for p in printed.split()]
        assert all(abs(z-to_frame(w))<1.e-5 for z,w in zip(xy,triangles[n-1]))
    if stage==2:
        order=[int(g.get('data-leaf')) for g in panel.findall('s:g',ns)]
        assert order.index(9)<order.index(1) and order.index(6)<order.index(7)
    mark=panel.find(f's:path[@data-hinge="{next_joint}"]',ns).get('d')
    marker=[complex(*map(float,p.split(','))) for p in mark[1:].split('L')]
    assert all(abs(z-to_frame(w))<1e-5 for z,w in zip(marker,triangles[next_joint-1][1:]))
assert svg.find('.//s:path[@id="gauge-x"]',ns).get('d')=='M247 190 V187 H287 V190'
assert svg.find('.//s:path[@id="gauge-y"]',ns).get('d')=='M244 147 H247 V187 H244'
print('Independent checks: 20 intermediate leaf projections, prescribed layer order, two marked hinge lines and both 40 mm axes verified.')
