"""Hand-authored Paimon likeness from native UI shapes, not an official model.

Only verified StaticReference primitives are used, so no arbitrary PNG import is
assumed. One container moves the complete character and preserves child layout.
"""

def paimon(node, name, x=0, y=0, scale=1):
    root=node('container',name,x,y,100,120,disableKeyEventPassthrough=False,
              disableCursorEventPassthrough=False)
    for t in root['transformByPlatform'].values():
        t['scale']={'x':scale,'y':scale,'z':1}
    parts=[]
    def shape(label,x,y,w,h,color,kind=100002,angle=0):
        n=node('image',name+'_'+label,x,y,w,h,imageId=kind,imageColor=color)
        for t in n['transformByPlatform'].values():t['rotation']['z']=angle
        parts.append(n)
    navy=0xff303854;coral=0xffedb2a8;white=0xfffffaf1;shade=0xffd9dfeb
    # Cape and floating boots; back-to-front authoring.
    shape('CapeBorder',0,-12,51,52,coral,100003,180)
    shape('Cape',0,-12,46,48,navy,100003,180)
    for i,(sx,sy,sz) in enumerate([(-17,-4,3),(16,-7,4),(-12,-20,2),(11,-22,3),(0,-32,3)]):
        shape('CapeStar'+str(i),sx,sy,sz,sz,white,100004)
    for side in [-1,1]:
        suffix='L' if side<0 else 'R'
        shape('Leg'+suffix,side*7,-29,7,20,0xffffddc5,angle=side*-12)
        shape('Boot'+suffix,side*9,-38,10,14,white,angle=side*-18)
        shape('BootTip'+suffix,side*10,-44,10,4,shade,angle=side*-18)
        shape('BootMark'+suffix,side*9,-38,4,6,coral,100004)
        shape('SleeveEdge'+suffix,side*20,-4,13,24,shade,angle=side*53)
        shape('Sleeve'+suffix,side*20,-3,11,23,white,angle=side*53)
        shape('Hand'+suffix,side*29,-7,8,8,0xffffdbc2)
    shape('Body',0,-10,25,34,white)
    shape('Tunic',0,-18,36,23,white,100003)
    shape('TunicMark',0,-19,9,9,coral,100004)
    shape('Scarf',0,0,25,13,coral)
    shape('ScarfIn',0,2,15,7,0xffffdcc4)
    shape('ChestMark',0,-7,7,7,navy,100004)
    # Rounded bob, shaded silhouette, skin and bangs.
    shape('HairShadow',0,18,48,46,shade)
    shape('Hair',0,20,46,44,white)
    shape('BackCurlL',-21,8,13,30,white,100003,185)
    shape('BackCurlR',21,8,13,30,white,100003,175)
    shape('EarL',-17,13,7,10,0xffffdfc8)
    shape('EarR',17,13,7,10,0xffffdfc8)
    shape('Face',0,14,34,32,0xffffdfc8)
    shape('FaceLight',0,17,32,26,0xffffe6d1)
    shape('FringeBase',0,31,40,19,white)
    for i,(sx,sy,w,h,angle) in enumerate([(-15,23,13,20,164),(-7,24,14,19,180),(4,25,15,16,195),(15,23,11,21,195)]):
        shape('Fringe'+str(i),sx,sy,w,h,white,100003,angle)
    for side in [-1,1]:
        suffix='L' if side<0 else 'R'
        shape('Lash'+suffix,side*7,14,8,2.5,navy,angle=side*-10)
        shape('Eye'+suffix,side*7,11,6.3,9,navy)
        shape('Iris'+suffix,side*7,9.5,4.5,5,0xff677eae)
        shape('EyeLight'+suffix,side*7-1,13,2,2.8,white)
        shape('Cheek'+suffix,side*12,5,6,2.5,0xfff6b7ac)
    shape('Smile',0,3,5.5,3.5,0xffb8676d)
    shape('SmileTop',0,4.5,7,3.5,0xffffdfc8)
    shape('HairClip',-18,27,13,13,navy,100004,20)
    shape('HairClipLight',-18,27,4,4,0xff646b8d,100004)
    # Coral crown, hollow and visibly floating above the hair.
    shape('Halo',0,48,37,10,coral,100006,-10)
    for i,(sx,sy,h) in enumerate([(-14,53,7),(0,55,10),(14,56,7)]):
        shape('HaloPoint'+str(i),sx,sy,5,h,coral,100004,-10)
    root['children']=list(reversed(parts))
    return root
