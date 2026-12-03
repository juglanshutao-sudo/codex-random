"""Skyline terminus. All dimensions and depths are in millimetres."""
CENTRES = (34, 90, 146)
DEPTHS = (0, 8, 16, 24, 32, 40)
EYE_Y = 43
DISTANCE = 42
TITLES = ('送站的人', '车里的她', '守灯的人')
MARKS = ('○','◇','△')
ENDINGS = ('我举着左手', '右手还暖着', '请明早来领')
STORIES = ('他举起红手套去追那扇窗。尾灯拐了弯，手套落了，举着的手却还没有放下来。', '车轮压过接缝。她摸到口袋里那只手套，把它贴在起雾的玻璃上。', '值班人捡起长椅底下的一只红手套，把它夹进明天第一班车的失物簿。')
W, H = 180, 88

def silhouette(cx, art):
    """Clockwise cut boundary. Bottom projections are integral to the ground."""
    if art == 0:
        half, top, bottom = 17, 25, 60
        return [(cx-half+3,top),(cx+half-3,top),(cx+half,top+3),(cx+half,bottom-3),
                (cx+half-3,bottom),(cx-half+3,bottom),(cx-half,bottom-3),(cx-half,top+3)]
    if art == 1:
        top = [(cx-25,16),(cx-17,18),(cx-12,22),(cx-8,20),(cx+17,24),(cx+24,18)]
        return top+[(cx+24,63),(cx-25,70)]
    if art == 2:
        return [(cx-23,22),(cx-15,15),(cx-6,12),(cx+12,12),(cx+21,16),(cx+25,22),
                (cx+25,65),(cx+17,66),(cx+17,70),(cx-22,70),(cx-22,63)]
    if art == 3:
        # One person shaped into the lower edge of each window. Each has a different gesture.
        people = [
            [(-4,68),(-5,56),(-4,49),(-1,44),(-4,41),(-4,37),(-7,36),(-10,38),(-10,42),(-8,44),(-11,47),(-15,43),(-17,38),(-20,39),(-19,45),(-13,52),(-12,58),(-14,68)],
            [(-2,68),(-3,57),(-6,54),(-6,50),(-1,47),(0,43),(-3,42),(-5,45),(-8,46),(-8,44),(-6,42),(-7,38),(-11,37),(-14,39),(-13,44),(-11,45),(-14,49),(-16,57),(-13,63),(-12,68)],
            [(-3,68),(-4,58),(-7,52),(-3,54),(-1,51),(-2,48),(-5,50),(-9,46),(-8,44),(-6,43),(-7,40),(-3,39),(-3,37),(-7,36),(-9,33),(-14,33),(-17,36),(-15,40),(-13,41),(-13,45),(-17,47),(-19,52),(-22,54),(-20,61),(-16,60),(-17,64),(-15,68)]]
        # Each aperture also borrows its upper silhouette from its particular vantage.
        crowns=[
            [(-25,17),(-17,17),(-17,23),(-19,25),(-19,29),(-16,31),(-12,31),(-9,29),(-9,25),(-13,23),(-13,17),(24,17)],
            [(-25,20),(3,20),(3,25),(1,28),(2,30),(7,30),(8,27),(6,25),(6,20),(24,20)],
            [(-25,17),(24,17)]]
        crown=[(cx+u,y) for u,y in crowns[CENTRES.index(cx)]]
        return crown+[(cx+25,21),(cx+25,68)] + [(cx+x,y) for x,y in people[CENTRES.index(cx)]] + [(cx-25,68)]
    if art == 4:
        if cx==CENTRES[2]:
            return [(cx-26,12),(cx+26,12),(cx+26,63),(cx+23,63),(cx+23,39),(cx+25,37),(cx+25,32),(cx+23,30),(cx+19,30),(cx+17,32),(cx+17,37),(cx+20,39),(cx+20,62),(cx+12,62),(cx+12,64),(cx-26,64)]
        return [(cx-26,12),(cx+26,12),(cx+26,63),(cx+23,63),(cx+23,59),
                (cx+19,59),(cx+19,62),(cx+12,62),(cx+12,64),(cx-26,64)]

def project(point,eye,z):
    t = DISTANCE / (DISTANCE+z)
    return tuple(a+(b-a)*t for a,b in zip(eye,point))

def within(p, polygon):
    x,y=p
    inside=False
    for (a,b),(c,d) in zip(polygon,polygon[1:]+polygon[:1]):
        if (b>y)!=(d>y) and x < (c-a)*(y-b)/(d-b)+a:
            inside=not inside
    return inside

def v0():
    # Worst x-extent of each text band, projected to the front from the far plane.
    for origin in CENTRES:
        for target in CENTRES:
            pts=[project((target+s,51),(origin+err,43),40)[0] for s in (1,17) for err in (-3,3)]
            visible=min(pts)>origin-17 and max(pts)<origin+17
            disjoint=max(pts)<origin-17 or min(pts)>origin+17
            assert (visible if target==origin else disjoint), (origin,target,pts)
            print(f'{origin:3} -> {target:3}   [{min(pts):.2f}, {max(pts):.2f}]   '+('READ' if visible else 'MASKED'))

if __name__=='__main__':
    v0()
