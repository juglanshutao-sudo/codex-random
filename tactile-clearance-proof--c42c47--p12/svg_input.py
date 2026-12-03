"""Flatten a defined subset of SVG while preserving circular stroke geometry."""
import cmath
import math
import re
import xml.etree.ElementTree as ET

SVG='{http://www.w3.org/2000/svg}'
NUMBER=r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?'
IDENTITY=(1+0j,0j)
PAINT={'stroke','stroke-width','stroke-linecap','stroke-linejoin','fill'}

def tokens(s,pattern):
    out=[]
    last=0
    for m in re.finditer(pattern,s):
        if s[last:m.start()].strip(' ,\r\n\t'): raise ValueError('未支持的语法')
        out.append(m.group())
        last=m.end()
    if s[last:].strip(' ,\r\n\t'): raise ValueError('未支持的语法')
    return out

def compose(outer,inner):
    a,b=outer
    c,d=inner
    return a*c,a*d+b

def transform(s):
    result=IDENTITY
    for cmd in tokens(s,r'[A-Za-z]+\s*\([^()]*\)'):
        name,body=cmd.split('(')
        v=[float(t) for t in tokens(body[:-1],NUMBER)]
        if not all(math.isfinite(x) for x in v): raise ValueError('无效变换')
        if name.strip()=='translate' and len(v) in (1,2): item=(1,complex(v[0],v[1] if len(v)>1 else 0))
        elif name.strip()=='scale' and len(v) in (1,2) and v[0]!=0 and v[-1]==v[0]: item=(v[0],0)
        elif name.strip()=='rotate' and len(v) in (1,3):
            z=cmath.exp(1j*math.radians(v[0]))
            center=complex(*v[1:]) if len(v)==3 else 0
            item=z,center*(1-z)
        elif name.strip()=='matrix' and len(v)==6 and v[0]==v[3] and v[1]==-v[2] and (v[0] or v[1]):
            item=complex(*v[:2]),complex(*v[4:])
        else: raise ValueError('非等比、镜像或未支持的变换')
        result=compose(result,item)
    return result

def linear_path(d):
    parts=tokens(d,NUMBER+'|[A-Za-z]')
    if not parts or parts[0] not in ('m','M'): raise ValueError('路径须从 M 开始')
    pts=[]
    i=0
    cmd=''
    p=0j
    while i<len(parts):
        if parts[i].isalpha():
            cmd=parts[i]
            i+=1
        if cmd not in ('M','m','L','l','H','h','V','v') or (pts and cmd in ('M','m')):
            raise ValueError('仅测量单段开放 M/L/H/V 路径，曲线、闭合和多子路径须复核')
        count=1 if cmd.lower() in ('h','v') else 2
        vals=parts[i:i+count]
        if len(vals)!=count or any(x.isalpha() for x in vals): raise ValueError('路径坐标不完整')
        x=float(vals[0])
        if cmd.lower()=='h': p=complex(x+(p.real if cmd=='h' else 0),p.imag)
        elif cmd.lower()=='v': p=complex(p.real,x+(p.imag if cmd=='v' else 0))
        else: p=complex(x,float(vals[1]))+(p if cmd.islower() else 0)
        pts.append(p)
        i+=count
        if cmd in ('M','m'): cmd='L' if cmd=='M' else 'l'
    if len(pts)<2: raise ValueError('缺少线段')
    return pts

def flatten(root):
    def walk(e,parent,paint):
        tag=e.tag.removeprefix(SVG)
        ident=e.get('id',tag)
        try:
            mat=compose(parent,transform(e.get('transform','')))
            inherited=paint|{k:v for k,v in e.attrib.items() if k in PAINT}
            if tag=='g':
                if set(e.attrib)-PAINT-{'id','transform'}: raise ValueError('未支持的组属性，整组未测')
                for child in e: yield from walk(child,mat,inherited)
                return
            attrs=inherited|dict(e.attrib)
            attrs.pop('transform',None)
            if tag=='path':
                pts=linear_path(attrs.pop('d',''))
                attrs['points']=' '.join(f'{p.real},{p.imag}' for p in pts)
                tag='polyline'
            node=ET.Element(SVG+tag,attrs)
            node.extend(e)
            yield node,mat,None
        except ValueError as ex:
            yield e,IDENTITY,f'{ident} · {ex}'
    for child in root: yield from walk(child,IDENTITY,{})
