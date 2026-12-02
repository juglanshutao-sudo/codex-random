"""Three original plates. Each returns separate burnishing tools, not a finished bitmap."""
import numpy as np
from plate import grid, cloud

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

def stroke(x, y, a, b, width):
    """Distance to a line segment in aspect-corrected coordinates."""
    dx,dy = b[0]-a[0], (b[1]-a[1])*.72
    px,py = x-a[0], (y-a[1])*.72
    t = np.clip((px*dx+py*dy)/(dx*dx+dy*dy),0,1)
    return 1-smooth(width*.32,width,np.hypot(px-t*dx,py-t*dy))

def beacon(x,y,rng,size):
    w,h = size
    mist = cloud(rng,size,10)
    haze = cloud(rng,size,27)
    grain = cloud(rng,size,88)
    ripple = rng.uniform(0,6,4)
    horizon = .582 + .005*np.sin(19*x)
    sea = smooth(horizon-.002,horizon+.004,y)
    sky = (1-sea) * (.12+.44*smooth(.12,.60,y))
    clouds = (mist*.43 + haze*.23) * (1-sea) * (.25+.75*smooth(0,.59,y))
    beamcenter = .23 + (x-.714)*.17
    aperture = .006 + np.maximum(.714-x,0)*.101
    beam = (1-smooth(aperture*.14,aperture,np.abs(y-beamcenter))) * smooth(.74,.704,x)
    beam *= (.49+.51*np.clip(x+.2,0,1))*(.82+.18*haze)
    farline = .565-.02*np.sin(8*x+.75)-.012*np.sin(23*x+2)-.006*np.sin(44*x+1)
    distant = smooth(farline,farline+.003,y)*(1-sea)
    sky *= 1-.75*distant
    clouds *= 1-.78*distant
    depth = np.clip((y-.57)/.43,0,1)
    water = sea*(.31-.24*depth + .16*haze)
    water_phase = 185*np.log(1+1.8*depth) + 5*np.sin(9*x+8*y+ripple[0])
    water_phase += 2.7*np.sin(26*x-14*y+ripple[1]) + 1.5*np.sin(53*x+16*y)
    crests = smooth(.60,.99,np.cos(water_phase))
    broken = smooth(.28,.81,grain*.52 + .48*(.5+.5*np.sin(29*x+45*y+ripple[2])))
    glints = sea*crests*broken*(.29+.60*np.exp(-((x-.57)/(.09+.25*depth))**2))
    coast = .899 - .34*smooth(.49,.80,x) - .007*np.sin(110*x) - .006*np.sin(30*x)
    coast += .067*smooth(.82,.99,x)
    land = smooth(coast,coast+.003,y) * smooth(.44,.55,x)
    # Sky behind the tower, balcony and lantern is left untouched by the scraper.
    left = .690 + .013*(.60-y)/.33
    right = .742 - .014*(.60-y)/.33
    tower = (x>left)&(x<right)&(y>.267)&(y<.625)
    deck = (abs(x-.716)<.026)&(abs(y-.268)<.005)
    lantern = (abs(x-.716)<.014)&(y>.222)&(y<.265)
    roof = (abs(x-.716)<.023*np.clip((y-.198)/.022,0,1))&(y<.224)
    cap = tower|deck|lantern|roof
    visible = (1-land)*(1-cap)
    field = (sky+water)*visible
    model = (clouds+sea*.13+beam*.96)*visible
    face = tower*np.clip(1-(x-left)/(right-left),0,1)**1.7
    face *= .79 - .32*((y>.33)&(y<.364))
    window = (abs(x-.709)<.003)&(y>.39)&(y<.418)
    face *= 1-window
    lens = lantern * np.exp(-((x-.714)/.011)**2-((y-.242)/.017)**2)
    rockrim = land*np.exp(-((y-coast)/.009)**2) * (.22+.55*grain)
    detail = glints*visible + face + .99*lens + rockrim
    return {"air-and-water":field,"weather-and-beam":model,"lamp-and-wake":detail}

def moth(x,y,rng,size):
    # Folded symmetry, four independent lobe outlines and a toothed trailing edge.
    tilt = (x-.485)*.13
    v = y-.485+tilt
    u = np.abs(x-.485+.022*(y-.485))
    upper = -.017 - .280*smooth(0,.33,u) - .072*smooth(.28,.43,u)
    lower = .033 + .094*np.sin(np.pi*np.minimum(u/.43,1)) - .34*smooth(.18,.445,u)
    lower += .008*np.cos(u*120)*smooth(.04,.16,u)
    fore = smooth(0,.005,v-upper)*smooth(0,.005,lower-v)*(1-smooth(.429,.447,u))
    hind_u = u + .035
    hind = 1 - np.sqrt(((hind_u-.165)/.148)**2+((v-.13-.22*u)/.157)**2)
    rear = smooth(-.008,.016,hind)
    wing = np.maximum(fore,rear)
    paper = cloud(rng,size,64)
    fog = cloud(rng,size,8)
    ground = (.045+.16*fog)*(1-wing) + wing*(.29+.23*paper)
    stripe_coord = v - (.047-.62*u + .063*np.sin(7.8*u))
    band = np.exp(-((stripe_coord+.055)/.023)**2)+.48*np.exp(-((stripe_coord+.094)/.011)**2)
    scallop = (.5+.5*np.cos(u*102+v*5))*.045
    hindbands = .30*(.5+.5*np.cos(44*hind+scallop*60))*smooth(-.025,.22,hind)
    # Veins fan from both wing roots. Unburnished channels divide the scales.
    veins = np.zeros_like(wing)
    for end in [(.115,-.072),(.22,-.22),(.31,-.29),(.423,-.31),(.39,-.138),(.29,-.025),
                (.23,.03),(.272,.175),(.215,.255),(.151,.284),(.082,.248)]:
        veins = np.maximum(veins,stroke(u,v,(.012,.006),end,.0033))
    edge = (np.exp(-((v-upper)/.005)**2)+.65*np.exp(-((v-lower)/.007)**2))*fore
    eyes = np.sqrt(((u-.216)/.048)**2+((v+.091)/.052)**2)
    ocelli = np.exp(-((eyes-.80)/.16)**2)+.77*np.exp(-((eyes-.25)/.11)**2)
    lower_eyes = np.hypot((u-.177)/.046,(v-.155)/.047)
    spots = np.exp(-((lower_eyes-.71)/.16)**2)
    eye_dark = smooth(.61,.88,eyes)*smooth(.49,.73,lower_eyes)
    model = wing * ((.13 + .63*band*fore+hindbands*(1-fore))*(1-.89*veins)) * eye_dark
    scales = .11*(.5+.5*np.sin(310*u+21*np.sin(v*11)))*paper
    detail = wing*(.83*ocelli+.54*spots+edge+scales)
    body = np.sqrt((u/.024)**2+((v-.025)/.184)**2)
    torso = 1-smooth(.78,1.03,body)
    ground *= 1-.86*torso
    model *= 1-torso
    detail = detail*(1-torso) + torso*(.22+.34*(.5+.5*np.cos(195*v)))*(.5+.5*paper)
    antenna = np.exp(-((v-(-.131-1.65*u+5*u*u))/.0045)**2)*(u<.13)*(v<-.125)
    comb = np.exp(-((v+.124+1.65*u-5*u*u)/.021)**2)*(.5+.5*np.cos(510*u-47*v))**4*(u<.12)*(u>.016)
    return {"specimen-and-air":ground,"wing-bands":model,"ocelli-and-antennae":detail+.79*antenna+.55*comb}

def honesty(x,y,rng,size):
    # Dried Lunaria racemes. Each seed pod uses a tapered ellipse with a central seam.
    paper = cloud(rng,size,64)
    fog = cloud(rng,size,9)
    back = (.055+.18*fog)*(.5+.5*x)
    stems = np.zeros_like(paper)
    pods = np.zeros_like(paper)
    ribs = np.zeros_like(paper)
    for a,b in [((.29,1.05),(.49,.48)),((.489,.481),(.61,.12)),((.44,.62),(.27,.38)),
                ((.46,.56),(.66,.39)),((.39,.77),(.24,.68)),((.39,.78),(.66,.64)),
                ((.52,.40),(.41,.25)),((.57,.25),(.73,.20)),((.38,1.04),(.20,.75)),
                ((.70,1.04),(.79,.57)),((.75,.80),(.855,.72))]:
        stems = np.maximum(stems,stroke(x,y,a,b,.0048))
    specs = [(.612,.151,.071,.106,-.3),(.262,.36,.084,.116,-.52),(.68,.355,.087,.126,.41),
             (.214,.66,.077,.105,-.77),(.68,.60,.092,.115,.56),(.407,.224,.058,.093,-.46),
             (.748,.176,.058,.089,.71),(.179,.723,.049,.072,-.77),(.79,.56,.048,.091,.19),
             (.86,.691,.048,.075,.65)]
    for i,(cx,cy,rx,ry,angle) in enumerate(specs):
        dx,dy = x-cx,(y-cy)*.72
        co,si = np.cos(angle),np.sin(angle)
        u=(dx*co-dy*si)/rx
        v=(dx*si+dy*co)/(ry*.72)
        u = u*(1+.28*abs(v))
        r=np.hypot(u,v)
        leaf=1-smooth(.976,1.017,r)
        level= .28+.29*(1-r*.5)+.23*paper+.19*(u*.45-v*.18)
        if i>=7:
            level *= .58
        pods=pods*(1-leaf)+leaf*level
        vein=np.exp(-((u-.13*np.sin(v*3.6))/.045)**2)
        rind=np.exp(-((r-.943)/.041)**2)
        # The thin inner membrane radiates from the seam in two sets of oblique veins.
        capillary=(.5+.5*np.cos(44*v-13*abs(u)+2*np.sin(u*6)))**12
        seed = np.exp(-((u-.32)/.19)**2-((v+.24)/.27)**2)
        ribs = ribs*(1-leaf)+leaf*(rind*.81+.65*vein+.23*capillary+.08*paper)
        pods *= 1-leaf*seed*.77
        back *= 1-leaf*.68
        stems *= 1-leaf
    return {"winter-air":back,"silk-and-stems":pods+.69*stems,"seams-and-membranes":ribs}

SUBJECTS = {"beacon":beacon,"moth":moth,"honesty":honesty}

def make_subject(name,width,seed):
    x,y=grid(width)
    rng=np.random.default_rng(np.random.SeedSequence([seed,71]))
    return SUBJECTS[name](x,y,rng,(width,y.shape[0]))
