"""Original carved drawings, drawn in paper coordinates on one horizontal block."""
import math, random, re
import numpy as np
from PIL import Image,ImageDraw

W,H,GAP=292,402,14
WIDTH=W*3+GAP*2

class Sketch:
    def __init__(self,w,h,scale=2):
        self.scale=scale
        self.image=Image.new('L',(w*scale,h*scale),1)
        self.draw=ImageDraw.Draw(self.image)
    def pts(self,points):
        return [(round(x*self.scale),round(y*self.scale)) for x,y in points]
    def poly(self,points,v):
        self.draw.polygon(self.pts(points),fill=v)
    def line(self,points,v,w=1):
        self.draw.line(self.pts(points),fill=v,width=max(1,round(w*self.scale)),joint="curve")
    def oval(self,box,v):
        self.draw.ellipse([round(n*self.scale) for n in box],fill=v)
    def path(self,data,v,w=0):
        tokens=iter(re.findall(r'[MLCQZ]|-?(?:\d+\.?\d*|\.\d+)', data))
        points=[]
        def point(): return np.array([float(next(tokens)),float(next(tokens))])
        for op in tokens:
            if op in ('M','L'): points.append(point())
            elif op in ('C','Q'):
                start=points[-1]
                a=point()
                b=point()
                if op=='C': c=point()
                for t in np.linspace(0,1,13)[1:]:
                    u=1-t
                    points.append(u**2*start+2*u*t*a+t*t*b if op=='Q' else
                                  u**3*start+3*u*u*t*a+3*u*t*t*b+t**3*c)
            elif op=='Z': points.append(points[0])
        if w: self.line(points,v,w)
        else: self.poly(points,v)

def sky(d,idx,r):
    # Ragged oblique sweeps expose block grain around the rising disc.
    base=[1,2,3][idx]
    d.poly([(0,0),(W,0),(W,240),(0,240)],base)
    sun=[(74,92,38),(211,81,37),(251,66,21)][idx]
    x,y,s=sun
    d.oval((x-s,y-s,x+s,y+s),[0,1,0][idx])
    if idx==2:
        d.oval((x-26,y-28,x+8,y+8),3)
    for i in range([42,52,86][idx]):
        x0=r.uniform(-30,W+10); y0=r.uniform(5,202)
        if (x0-x)**2+(y0-y)**2<(s+7)**2: continue
        if idx==2 and x0>156 and 142<y0<162: continue
        length=r.uniform(6,56); h=r.uniform(.3,1.7)
        level=[0,1,2][idx]
        d.poly([(x0,y0),(x0+length*.3,y0-h),(x0+length,y0-r.uniform(0,3)),
                (x0+length*.43,y0+.2)],level)
    # Distant low sandbanks draw the three panels into a single horizon.
    shore=[(0,198),(28,192),(51,194),(78,187),(94,187),(106,182),(127,182),
           (150,177),(176,181),(193,177),(219,184),(245,183),(268,178),(W,179)]
    shore=[(x,y+[8,0,10][idx]) for x,y in shore]
    d.poly(shore+[(W,240),(0,240)],2 if idx==0 else 1)
    for _ in range(75):
        x0=r.uniform(-8,W); y0=r.uniform(202,227)
        d.line([(x0,y0),(x0+r.uniform(2,23),y0-.4)],1 if idx==0 else 2,.55)

def water(d,idx,r):
    y0=[220,223,226][idx]
    d.poly([(0,y0),(W,y0-5),(W,H),(0,H)],3)
    for band in range(13):
        y=y0+8+band*14
        for _ in range(12):
            x=r.uniform(-35,W+8); yy=y+r.uniform(-3,3)
            le=r.uniform(5,58)*(1+band*.018)
            h=r.uniform(.65,2.1)*(1+band*.04)
            color=r.choices([0,1,2,4],weights=[2,4,2,1])[0]
            d.poly([(x,yy),(x+le*.23,yy-h*.6),(x+le*.62,yy-h),
                    (x+le,yy-h*.2),(x+le*.45,yy+.18)],color)
    # The bird's reflection breaks into short wooden scallops.
    if idx!=2:
        cx=[150,166][idx]
        for n in range(21):
            yy=280+4.8*n; dx=math.sin(n*.82)*8+r.uniform(-5,5)
            le=(28-n*.75)*r.uniform(.6,1.6)
            d.poly([(cx+dx-le,yy),(cx+dx+le,yy-2),(cx+dx+le*.5,yy+1.5)],4)

def grasses(d,idx,r):
    # A foreground stand, moving left to right as the bird leaves the page.
    left=[True,False,True][idx]
    bases=[16,272,21]
    for _ in range([42,35,25][idx]):
        x=bases[idx]+r.gauss(0,21); y=H+r.uniform(4,30)
        length=r.uniform(47,175); bend=r.uniform(8,45)*(1 if left else -1)
        tip=(x+bend,y-length)
        d.path(f'M {x-2} {y} Q {x+bend*.17} {y-length*.56} {tip[0]} {tip[1]} Q {x+bend*.33} {y-length*.55} {x+2} {y} Z',4)
        for fact,side in [(.32,-1),(.53,1),(.72,1)]:
            xx=x+bend*fact**1.7; yy=y-length*fact
            reach=r.uniform(6,22)*side
            d.path(f'M {xx} {yy} Q {xx+reach*.35} {yy-15} {xx+reach} {yy-25} Q {xx+reach*.55} {yy-8} {xx} {yy} Z',4)
        if r.random()<.45:
            tx,ty=tip
            d.path(f'M {tx} {ty+7} Q {tx-3} {ty-5} {tx+4} {ty-18} Q {tx+6} {ty-5} {tx} {ty+7} Z',4)

def wader(d):
    # Wading profile. The neck turns back before the cheek and long level bill.
    for pts in [[(145,250),(141,285),(132,317),(126,321)],
                [(161,248),(168,279),(167,299),(178,303)]]:
        d.line(pts,4,2.3)
        x,y=pts[-1];d.line([(x-6,y+1),(x,y),(x+6,y+1)],4,1)
    d.path('M 75 260 Q 91 242 106 225 C 129 207 154 212 168 202 C 183 193 172 184 166 175 C 153 156 157 138 169 128 C 180 117 192 119 197 127 L 231 132 L 196 136 C 188 144 178 143 176 154 C 175 160 188 176 191 185 C 200 208 185 232 165 245 Q 138 268 112 259 L 88 266 L 97 256 Z',4)
    d.path('M 172 132 C 174 124 189 121 194 127 L 213 132 L 194 131 C 188 138 176 136 171 147 C 162 161 179 174 181 183 Q 163 168 162 155 Q 161 140 172 132 Z',0)
    d.path('M 186 182 C 194 203 175 220 161 226 Q 147 233 139 252 C 161 246 190 226 191 204 Q 191 190 186 182 Z',1)
    d.path('M 88 253 Q 115 216 152 216 Q 164 214 174 208 Q 166 223 152 235 Q 123 249 88 253 Z',3)
    for j in range(7):
        x=91+j*4; y=253-j*.7
        d.path(f'M {x} {y} Q {x+20} {y-14-j} {x+42} {y-18-j*1.7}',1 if j%3==0 else 4,.85)
    d.path('M 166 137 Q 153 143 144 153 Q 150 143 163 133 Z',4)
    d.oval((183.7,127,188,131.3),1);d.oval((185,128,187,130.2),4)
    d.line([(198,132),(219,133)],1,.7)

def leap(d):
    # Leading wing opens upward; the trailing wing folds below the horizon.
    d.path('M 140 208 C 136 183 122 162 103 141 Q 99 132 94 119 L 107 128 L 99 110 L 116 124 L 110 105 L 126 121 L 123 104 Q 163 137 168 190 Z',3)
    d.path('M 139 218 Q 127 230 117 245 L 107 262 L 98 269 M 98 269',4,2.4)
    d.path('M 153 220 L 143 245 L 124 261 L 116 264',4,2.2)
    d.path('M 97 227 C 113 213 118 200 133 197 C 148 191 159 191 171 180 Q 181 170 187 162 Q 196 148 205 149 L 230 154 L 206 158 Q 199 165 191 164 Q 179 187 173 196 Q 165 217 144 224 Q 125 232 107 229 L 93 234 Z',4)
    d.path('M 142 205 C 131 196 123 180 120 161 C 115 139 108 111 94 76 Q 106 78 121 101 Q 112 75 104 61 Q 119 64 136 97 Q 132 77 122 58 Q 140 69 150 97 Q 151 84 145 66 Q 162 80 163 107 Q 170 99 167 86 Q 179 101 175 126 Q 181 118 182 108 Q 186 138 175 162 Q 174 185 160 199 Z',4)
    d.path('M 141 196 C 130 177 129 159 124 143 Q 139 160 150 167 C 145 148 140 139 133 127 Q 156 144 163 155 Q 163 138 158 125 Q 173 143 169 163 L 164 181 L 152 195 Z',1)
    d.path('M 139 199 Q 150 204 168 192 Q 158 214 122 221 Z',3)
    for j in range(5):
        d.path(f'M {141+j*3.3} {187-j*3} Q {135+j*5} {140-j*2} {111+j*12} {90+j*2}',3,1.3)
    d.path('M 177 182 Q 191 160 197 155 Q 203 151 208 154 Q 204 157 198 158 Q 192 170 178 188 Z',0)
    d.oval((200,151.7,203.5,154.7),4)
    # The broken crescent and separated spray locate the foot's last water contact.
    d.path('M 78 275 Q 94 275 100 268 Q 96 277 86 278 Z',0)
    d.path('M 101 274 Q 111 269 115 263 Q 112 276 101 277 Z',0)
    d.path('M 111 276 Q 121 275 132 270 Q 125 278 112 278 Z',1)
    d.path('M 91 268 Q 86 263 87 258 Q 91 262 91 268 Z',0)
    # Water kick; white chips mark the moment the foot releases.
    for x,y,rx,ry in [(113,270,4,2),(105,278,8,1.5),(124,274,5,2),(119,266,1.4,3),(95,281,4,1)]:
        d.oval((x-rx,y-ry,x+rx,y+ry),0)

def flight(d):
    d.path('M 102 171 Q 80 180 54 180 L 43 183 L 50 182 Q 82 185 111 179 Z',4)
    d.path('M 111 166 Q 93 170 65 170 L 54 172 Q 83 176 114 173 Z',4)
    d.path('M 131 168 C 122 148 114 136 101 129 Q 74 118 51 108 L 65 113 L 43 98 L 62 106 L 41 90 L 61 99 L 48 84 Q 77 94 98 102 Q 131 118 149 152 Z',3)
    d.path('M 87 176 Q 104 167 118 160 Q 135 148 151 151 Q 167 153 180 148 Q 188 146 198 149 L 227 151 L 200 155 Q 192 160 185 156 C 174 158 166 171 152 175 Q 120 186 101 180 L 83 184 Z',4)
    # The near wing completes its downward stroke across the ochre sandbank.
    d.path('M 142 164 C 156 162 168 166 169 179 C 170 191 163 202 154 215 Q 139 235 105 254 Q 112 244 123 233 Q 107 245 88 250 Q 96 239 110 227 Q 94 236 76 239 Q 84 228 100 217 Q 83 223 68 224 Q 81 211 99 204 Q 86 208 74 206 Q 90 195 107 191 Q 128 185 139 174 Z',4)
    d.path('M 150 175 Q 159 170 163 178 Q 168 184 155 202 Q 150 211 135 223 Q 142 211 146 203 Q 135 214 117 221 Q 129 211 135 203 Q 121 211 105 212 Q 120 204 132 196 Q 144 186 150 175 Z',1)
    for j in range(5):
        d.path(f'M {151+j*2} {186+j*.7} Q {136+j*2} {207+j*2} {90+j*7} {216+j*7}',3,1.2)
    d.path('M 108 176 Q 129 162 149 164 Q 142 172 130 175 Z',3)
    d.path('M 157 166 C 171 157 181 145 193 151 L 206 151 Q 195 153 183 153 Q 169 168 157 166 Z',0)
    d.oval((191,149.6,194,152.3),4)

def compose(scale=2):
    whole=Image.new('L',(WIDTH*scale,H*scale),0)
    for i,subject in enumerate([wader,leap,flight]):
        d=Sketch(W,H,scale);r=random.Random(713160+i)
        sky(d,i,r);water(d,i,r);grasses(d,i,r);subject(d)
        whole.paste(d.image,(i*(W+GAP)*scale,0))
    return np.array(whole)
