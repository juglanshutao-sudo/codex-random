"""Describe color spaces of reachable PDF paint sources without simulating a RIP."""
import pikepdf as p

DEVICES = {"/DeviceGray":1, "/DeviceRGB":3, "/DeviceCMYK":4}
CIE = {"/CalGray":1, "/CalRGB":3, "/Lab":3}

def reference(obj):
    if getattr(obj,"objgen",(0,0)) == (0,0):
        return "direct"
    return "%d %d R" % obj.objgen

def color_space(space, scope, chain=()):
    """Return a JSON description, potentially available spot names, and precise gaps."""
    if len(chain)>=20:
        return {},[],["color-space recursion limit"]
    if isinstance(space,p.Name):
        name=str(space)
        if name in DEVICES:
            default="/Default"+name.removeprefix("/Device")
            rec={"family":name[1:],"components":DEVICES[name]}
            if default in scope.get("/ColorSpace",{}):
                return rec,[],["resource override "+default+" requires independent inspection"]
            return rec,[],[]
        if name in chain:
            return {"resource":name},[],["cyclic named color space "+name]
        target=scope.get("/ColorSpace",{}).get(name)
        if target is None:
            return {"resource":name},[],["unresolved named color space "+name]
        rec,inks,gaps=color_space(target,scope,(*chain,name))
        return {"resource":name,"definition":rec},inks,gaps
    if not isinstance(space,p.Array) or not len(space):
        return {},[],["missing or malformed color space"]
    family=str(space[0])
    rec={"family":family.lstrip("/"),"object":reference(space)}
    if family in CIE and len(space)>=2:
        rec["components"]=CIE[family]
        return rec,[],[]
    if family=="/ICCBased" and len(space)>=2 and isinstance(space[1],p.Stream):
        profile=space[1]
        count=profile.get("/N")
        rec.update(profile=reference(profile),components=count)
        return rec,[],[] if count in (1,3,4) else ["unsupported ICC channel count"]
    if family=="/Indexed" and len(space)>=4:
        base,inks,gaps=color_space(space[1],scope,(*chain,"Indexed"))
        rec.update(base=base,highest_index=int(space[2]))
        return rec,inks,gaps
    if family in {"/Separation","/DeviceN"} and len(space)>=4:
        names=[space[1]] if family=="/Separation" else list(space[1])
        if not all(isinstance(n,p.Name) for n in names):
            return rec,[],["invalid colorant name"]
        inks=[bytes(n)[1:].decode("utf-8") for n in names]
        alternate,_,gaps=color_space(space[2],scope,(*chain,family))
        rec.update(colorants=inks,alternate=alternate,tint_function=reference(space[3]))
        return rec,inks,gaps
    return rec,[],["unsupported color-space family "+family]
