"""原创岩层版画。用固定种子的断面、层带、刻痕和纸面颗粒绘制本地素材。"""
from PIL import Image, ImageDraw
from math import sin, cos
import random
from pathlib import Path

HERE=Path(__file__).resolve().parent
def tint(c,delta):
    return tuple(max(0,min(255,v+delta)) for v in c)
def noise(image,r,amount=5):
    px=image.load()
    for y in range(image.height):
        for x in range(image.width):
            d=r.choice([-amount,0,0,amount])
            px[x,y]=tint(px[x,y],d)
def canyon():
    r=random.Random(1409)
    w,h=1120,336
    im=Image.new('RGB',(w,h),(231,217,183)); d=ImageDraw.Draw(im)
    for _ in range(900):
        x,y=r.randrange(w),r.randrange(h); d.line((x,y,x+r.randrange(1,6),y),fill=(219,202,165))
    d.ellipse((736,23,826,113),fill=(193,81,44))
    for i in range(9):
        yy=76+i*5
        d.line((738,yy,828,yy), fill=(230,210,173))
    def skyline(points,c,side,depth,typ):
        for k in range(len(points)-1):
            a,b=points[k],points[k+1]
            dx=b[0]-a[0]
            if dx<=0:continue
            face=tint(c,r.choice([-10,-4,0,0,5,11]))
            floor=depth+12*sin(a[0]/61)
            coords=[a,b,(b[0],h),(a[0],h)]
            d.polygon(coords,fill=face)
            d.line([a,b],fill=tint(face,14),width=2)
            # 同一层理略带倾角，在台地折面处错移。
            for j in range(0,depth,6):
                y1=a[1]+j+r.randrange(3)
                y2=b[1]+j+r.randrange(3)
                lower=2 if j%18 else 4
                d.polygon([(a[0],y1),(b[0],y2),(b[0],y2+lower),(a[0],y1+lower)],fill=tint(face,r.choice([-16,-10,10,17])))
            for _ in range(int(dx*1.1)):
                t=r.random(); x=int(a[0]+t*dx); ytop=a[1]+t*(b[1]-a[1])
                y=int(ytop+r.random()*floor)
                if typ=='mesa':
                    d.line((x,y,x+r.randrange(-2,2),y+r.randrange(2,11)),fill=tint(face,-18))
                else:
                    d.line((x,y,x+r.randrange(2,8),y-2),fill=tint(face,-13))
            if dx<30 and abs(a[1]-b[1])>10:
                d.polygon([a,b,(b[0]+8,b[1]+39),(a[0]+4,a[1]+41)],fill=side)
    skyline([(0,231),(144,218),(246,204),(307,188),(341,190),(393,166),(461,174),(503,148),(557,161),(591,134),(629,144),(683,108),(712,116),(753,103),(789,119),(829,94),(857,103),(896,79),(920,92),(966,77),(995,84),(1063,55),(1120,76)],(151,159,139),(126,145,131),76,'ridge')
    skyline([(0,268),(113,255),(247,246),(347,217),(391,217),(415,205),(453,200),(467,174),(493,173),(503,150),(546,149),(557,176),(576,177),(589,192),(634,199),(666,181),(707,178),(721,153),(762,151),(777,133),(832,131),(846,146),(874,149),(890,170),(950,169),(993,135),(1018,111),(1093,109),(1120,90)],(91,124,116),(70,96,84),94,'mesa')
    skyline([(0,323),(126,321),(269,302),(366,280),(411,274),(443,262),(471,260),(491,247),(530,242),(544,221),(565,220),(579,185),(627,181),(638,208),(658,211),(671,238),(689,238),(707,258),(757,260),(802,243),(865,236),(895,216),(914,217),(932,200),(964,198),(982,166),(1048,160),(1064,176),(1083,177),(1090,193),(1120,195)],(171,99,66),(118,76,59),122,'mesa')
    skyline([(0,340),(286,331),(397,319),(493,305),(576,305),(657,290),(721,285),(803,265),(859,263),(891,250),(939,247),(958,232),(989,233),(1005,221),(1048,217),(1071,195),(1120,190)],(63,87,77),(46,68,61),108,'ridge')
    # 接景端为纸面留白；点阵式羽化模拟丝网印刷。
    px=im.load(); base=(242,238,221)
    for y in range(h):
        for x in range(455):
            alpha=min(1,max(0,(x-32-0.32*(h-y))/330))
            alpha=alpha*alpha*(3-2*alpha)
            c=px[x,y]
            px[x,y]=tuple(round(a*(1-alpha)+b*alpha) for a,b in zip(base,c))
    noise(im,r,4); im.save(HERE/'canyon.webp',quality=92)
def strata(name,palette,seed):
    r=random.Random(seed); w,h=900,150
    im=Image.new('RGB',(w,h),palette[0]); d=ImageDraw.Draw(im)
    def wave(x,y):
        return y+7*sin(x/100+y/47)+4*sin(x/47+y/42)+3*cos(x/22+y/55)+16*sin(x/360+y/47)
    y=-42
    while y<h+50:
        thick=r.choice([2,3,4,7,11,14])
        c=r.choice(palette); pts=[(x,wave(x,y)) for x in range(0,w+4,4)]
        d.polygon(pts+[(x,wave(x,y+thick)) for x in range(w,-1,-4)],fill=c)
        d.line(pts,fill=tint(c,-12),width=1)
        for _ in range(120):
            x=r.randrange(w); yy=r.uniform(y,y+thick)
            d.line((x,wave(x,yy),x+r.randrange(1,6),wave(x+3,yy)),fill=tint(c,r.choice([-17,16])))
        y+=thick
    noise(im,r,5); im.save(HERE/(name+'.webp'),quality=90)
canyon()
strata('sandstone',[(171,94,60),(191,120,78),(210,151,100),(226,175,124),(144,83,59),(195,132,86)],23)
strata('shale',[(72,99,91),(92,123,111),(120,145,126),(140,154,131),(106,128,113),(80,110,99)],43)
strata('basalt',[(105,100,111),(132,123,130),(156,145,144),(95,92,101),(118,115,123)],57)
