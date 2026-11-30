"""An original chibi Paimon drawn as exportable native control primitives."""

def paint_paimon(parent, image, prefix, scale):
    disc, triangle, star, ring = 100002, 100003, 100004, 100006
    pearl, hair, blush, rose = "fff9ee", "ffefd6", "ef9d91", "f4b4a7"
    ink, navy, skin = "33364c", "374969", "ffe1c8"

    def part(name, x, y, w, h, asset, color, angle=0):
        image(parent, prefix+name, x*scale, y*scale, w*scale, h*scale, asset, color, angle)

    # The floating cape and flared segments make the silhouette legible at player size.
    part("BlueCape", 0,-32, 69,76,triangle,navy)
    for side, sign in (("L",-1),("R",1)):
        part("Wing"+side, sign*29,-27, 22,58,triangle,"536281",-sign*41)
        part("WingStar"+side, sign*30,-41, 8,10,star,"cdd7ea")
        part("Tights"+side, sign*13,-65, 16,31,disc,pearl,sign*5)
        part("Boot"+side,sign*13,-84, 20,17,disc,"ccd1dd",sign*11)
        part("BootStar"+side,sign*13,-72, 6,10,star,rose)
    part("Body",0,-32, 45,52,disc,pearl)
    part("Skirt",0,-41, 64,47,triangle,pearl)
    part("Belt",0,-27, 46,9,disc,rose)
    part("BeltSpark",0,-27, 12,17,star,pearl)
    part("Cloak",0,-8, 56,23,disc,navy)
    part("CloakCollar",0,-7, 45,17,disc,rose)
    part("CollarStar",0,-15, 10,15,star,navy)
    part("Hem",1,-43, 11,15,star,rose)
    for sign, side in ((-1,"L"),(1,"R")):
        part("Sleeve"+side,sign*33,-16, 24,40,disc,pearl,-sign*45)
        part("Cuff"+side,sign*46,-25, 18,17,disc,rose)
        part("Hand"+side,sign*50,-26, 15,16,disc,skin)
    part("Silhouette",0,30, 99,95,disc,"eee3dc")
    part("BackHair",0,31, 100,98,disc,pearl)
    for sign, side in ((-1,"L"),(1,"R")):
        part("OuterWisp"+side,sign*42,20, 30,44,triangle,pearl,180-sign*17)
        part("LowerWisp"+side,sign*37,10, 26,36,triangle,"faf0e2",180+sign*7)
        part("Ear"+side,sign*31,13, 17,20,disc,skin)
    part("Chin",0,17, 73,54,disc,skin)
    part("Face",0,22, 77,63,disc,skin)
    for sign, side in ((-1,"L"),(1,"R")):
        part("Cheek"+side,sign*23,9, 12,5,disc,blush,-sign*9)
        part("Brow"+side,sign*16,36, 14,3,disc,"ae8b79",-sign*7)
        part("EyeEdge"+side,sign*15,21, 13,19,disc,ink,-sign*7)
        part("Eye"+side,sign*15,20, 11,15,disc,"626e98",-sign*6)
        part("Lash"+side,sign*19,28, 13,4,disc,ink,-sign*20)
        part("EyeGlint"+side,sign*15-2,24, 4,5,disc,"ffffff")
    part("Smile",0,8, 11,5,disc,"a16a70")
    part("SmileCover",0,10, 12,4,disc,skin)
    part("Bangs",0,48, 76,32,disc,pearl,-5)
    for idx,(x,y,w,h,angle) in enumerate(((-31,36,24,31,167),(-13,37,24,24,192),
                (5,40,28,28,170),(24,37,25,29,158),(38,33,17,34,185))):
        part("Fringe"+str(idx),x,y,w,h,triangle,hair if idx%3==0 else pearl,angle)
    part("HairStar", -33,45, 21,21,star,ink,32)
    part("HairStarCut", -32,45, 9,10,star,pearl,32)
    part("Halo",0,80, 65,17,ring,rose,-8)
    part("HaloPoint",17,89, 8,13,star,rose,-7)
    part("HaloGlint",-22,77, 6,10,star,"fff1d6")
