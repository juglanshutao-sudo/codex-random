"""Draw the original ink masters in fold coordinates and split integer deposits."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from scipy.interpolate import splprep,splev
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
PLATES=json.loads((ROOT/'src/plates.json').read_text())
W,H=576,720
Y,X=np.mgrid[0:H,0:W]
# Each wing outline is an individually drawn closed spline, in half-sheet coordinates.
SHAPES=[
([(5,329),(102,267),(238,182),(368,144),(486,118),(475,164),(435,253),(378,304),(290,331),(208,359),(82,388),(9,396)],[(6,349),(132,347),(244,322),(305,356),(313,416),(272,470),(222,481),(183,514),(155,498),(115,525),(71,502),(36,452)]),
([(7,343),(82,284),(158,235),(293,174),(424,166),(458,180),(404,201),(362,266),(276,316),(162,341),(16,389)],[(9,358),(116,350),(224,306),(284,346),(282,398),(230,450),(181,508),(165,589),(127,637),(142,549),(128,483),(65,448),(29,408)]),
([(8,315),(93,255),(177,184),(327,154),(429,163),(437,206),(426,244),(437,263),(407,283),(412,309),(359,321),(312,345),(168,378),(15,374)],[(10,354),(162,339),(278,315),(313,355),(291,392),(264,399),(250,433),(215,436),(183,463),(129,466),(94,479),(53,439)]),
([(4,352),(57,261),(116,167),(193,102),(255,81),(269,126),(254,190),(236,253),(177,307),(99,354),(14,386)],[(8,367),(102,340),(207,291),(303,296),(358,342),(351,397),(305,445),(222,467),(136,457),(61,430)]),
([(6,329),(73,264),(144,204),(230,174),(333,162),(396,192),(377,218),(302,225),(246,279),(169,315),(81,349),(10,388)],[(10,352),(112,340),(205,314),(232,345),(204,396),(154,451),(158,514),(197,558),(176,604),(130,606),(101,564),(109,492),(74,449),(36,404)]),
([(6,327),(89,273),(248,223),(419,146),(511,112),(470,160),(406,225),(315,290),(229,317),(120,333),(12,382)],[(7,365),(123,333),(239,307),(350,287),(315,340),(251,388),(142,438),(60,463),(37,421)])
]
def smooth_mask(points):
    px,py=zip(*(points+[points[0]]))
    t,_=splprep([px,py],s=0,per=True,k=2)
    xs,ys=splev(np.linspace(0,1,600),t)
    img=Image.new('L',(W,H));ImageDraw.Draw(img).polygon(list(zip(xs,ys)),fill=255)
    return np.array(img)>0
def field(rng,k):
    a=rng.normal(size=(H,W));b=gaussian_filter(a,k);return b/(b.std()+1e-9)
def rgba(mass,hue,pool):
    optical=1-np.exp(-4.9*mass/4095)
    c=np.array(hue)[None,None,:]; k=np.array([35,34,33])
    value=np.clip(.28+.47*(mass/4095)+.19*pool,0,1)[...,None]
    rgb=(c*(1-value)+k*value).astype('uint8')
    return np.dstack([rgb,(optical*255).astype('uint8')])
def body(image,n):
    d=ImageDraw.Draw(image);cx=W-.5;r=np.random.default_rng(820+n)
    def line(pts,fill,width):
        d.line([(round(x),round(y)) for x,y in pts],fill,width=width,joint='curve')
    for side in [-1,1]:
        t=np.linspace(0,1,90);ax=cx+side*(8+42*t+(23+n*2)*t*t);ay=304-99*t-17*np.sin(np.pi*t)
        line(list(zip(ax,ay)),(48,42,36,225),3)
        for z in range(8,82,3):
            length=11*np.sin(np.pi*z/90)+2
            line([(ax[z],ay[z]),(ax[z]+side*length,ay[z]+length*.5)],(56,48,41,198),2)
            line([(ax[z],ay[z]),(ax[z]-side*length*.55,ay[z]-length*.6)],(56,48,41,190),1)
        for j in range(3):
            line([(cx+side*4,339+j*13),(cx+side*(22+j*4),353+j*14),(cx+side*(31+j*9),344+j*18)],(48,44,39,195),2)
    d.polygon([(cx-8,312),(cx+6,309),(cx+13,337),(cx+8,400),(cx,433+n*2),(cx-7,409),(cx-13,342)],fill=(43,39,33,246))
    for _ in range(190):
        yy=r.uniform(314,407);width=10*(1-.65*(yy-314)/93);xx=cx+r.uniform(-width,width)
        line([(xx,yy),(xx+r.uniform(-2,2),yy+r.uniform(2,4))],(int(r.integers(63,111)),62,47,210),1)
    d.ellipse((cx-9,295,cx+9,316),fill=(46,41,36,247))
def make(n,spec,out):
    rng=np.random.default_rng(spec['seed'])
    large=field(rng,23);med=field(rng,5);fine=field(rng,1.1);raw=rng.normal(size=(H,W))
    a=field(rng,12);b=field(rng,14)
    xx=X+2.3*med+5.1*large+1.4*fine;yy=Y+3.3*field(rng,6)+5.2*b+1.5*fine
    masks=[smooth_mask(pts) for pts in SHAPES[n]]
    edges=[map_coordinates(distance_transform_edt(m)-distance_transform_edt(~m),[yy,xx],order=1,mode='nearest') for m in masks]
    edge=np.maximum(*edges)
    # Ink tide lines, branching capillaries, fibre gaps and different imposed reserves.
    wave=np.sin(.046*xx+.039*yy+large*.86+med*.23+1.5*np.sin(yy*.021+large*.44))
    vein=np.abs(np.sin(np.arctan2((yy-363)*1.05,xx+36)*19+1.2*large+.30*med))
    pool=.24*large+.23*med+.13*fine+.26*wave
    wash=np.clip(.65+.31*pool+.16*wave+.14*(vein<.13)-.41*np.exp(-((vein-.34)/.10)**2),.035,1.0)
    wash*=1-.82*np.exp(-((wave-.45)/.20)**2)*np.clip((xx-76)/160,0,1)
    if n in (0,3,4):
        cx,cy,rx,ry=[(270,249,40,23),(159,214,30,55),(153,561,25,25)][(0,3,4).index(n)]
        rad=np.hypot((xx-cx)/rx,(yy-cy)/ry)
        wash*=1-.94*np.exp(-((rad-.79)/.30)**2)
        if n==3: wash*=1-.88*(rad<.68)
    if n==2:
        for cx,cy in [(435,210),(420,263),(388,304),(289,392),(255,425)]:
            edge=np.minimum(edge,np.hypot(xx-cx,yy-cy)-12)
    if n==5: wash*=.82+.18*np.cos(np.arctan2(yy-389,xx+52)*27)
    wet=np.clip((edge+2)/4,0,1)
    wash=np.clip(wash+.30*np.exp(-((edge-6)/4.6)**2),0,1)
    # Detached specks live close to the torn edge; no generic paper texture outside.
    spread=(edge<0)&(edge>-18)&((fine+.6*med)>2.1)
    ink=(4095*np.clip(wet*wash+.23*spread,0,1)).astype('int32')
    texture=np.clip(.48+.18*a+.13*med+.14*fine+.10*raw,0,1)
    p=spec['p'];take=np.rint(ink*p*(.32+.30*texture)*np.clip((texture+p*.63-.57)*3,0,1)).astype('int32')
    left=ink-take
    assert np.array_equal(left+take,ink)
    orig=np.concatenate([rgba(ink,spec['color'],pool)[:,::-1],np.zeros((H,W,4),np.uint8)],axis=1)
    art=Image.fromarray(np.concatenate([rgba(left,spec['color'],pool)[:,::-1],rgba(take,spec['color'],pool)],axis=1));body(art,n)
    for suffix,img in [('print',art),('wet',Image.fromarray(orig))]:
        img.save(out/f'{n+1}-{suffix}.webp',quality=88,alpha_quality=95,method=4)
    return {'name':spec['name'],'input':int(ink.sum()),'remaining':int(left.sum()),'transfer':int(take.sum()),'empty_on_receiver':int(((ink>0)&(take==0)).sum()),'rgba_sha256':hashlib.sha256(art.tobytes()).hexdigest()}
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('out',type=Path);args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    if any(args.out.glob('*-*.webp')): parser.error('choose an empty output directory')
    rows=[make(n,s,args.out) for n,s in enumerate(PLATES)]
    print(json.dumps(rows,ensure_ascii=False,indent=2))
