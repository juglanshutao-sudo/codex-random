"""Loopback-only, stateless brush editor. A session file contains its complete working set."""
import argparse
import base64
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import numpy as np
from pigment import (uncertain_regions, ROOT, BUILTINS, REG, EDGE, fit, scores, normalize, validate_model,
                     validate_threshold, labels, library, image64, score16, mask_image, sha)
SAMPLE = ROOT/"evidence"/"museum-model.json"

def raw64(data):
    if not isinstance(data,str) or len(data)>16_000_000:
        raise ValueError("Invalid raster payload.")
    try:
        return base64.b64decode(data,validate=True)
    except ValueError as exc:
        raise ValueError("Invalid image encoding.") from exc

def read_plate(p):
    if not isinstance(p,dict) or not isinstance(p.get("id"),str):
        raise ValueError("Invalid plate.")
    key=p["id"]
    name=p.get("name")
    if not isinstance(name,str) or not 1<=len(name)<=140:
        raise ValueError("Invalid plate title.")
    if key in BUILTINS:
        im=library(key)
    elif re.fullmatch(r"user-[a-f0-9]{64}",key):
        data=p.get("image","")
        if not isinstance(data,str) or not data.startswith("data:image/png;base64,"):
            raise ValueError("Missing working raster.")
        im,_=normalize(raw64(data.split(",",1)[1]))
        if key!="user-"+sha(im.tobytes()+str(im.size).encode()):
            raise ValueError("Uploaded raster checksum mismatch.")
        transform=p.get("transform")
        if (not isinstance(transform,dict) or transform.get("working")!=list(im.size)
            or any(not isinstance(transform.get(k),list) or len(transform[k])!=2
                   or any(type(v)!=int or v<1 for v in transform[k]) for k in ("source","oriented"))):
            raise ValueError("Missing working transform.")
    else:
        raise ValueError("Unknown plate identifier.")
    st=p.get("strokes")
    labels(im.size,st)
    return key,im,st

def read_project(p):
    if not isinstance(p,dict) or p.get("format")!="pigment-tutor/1":
        raise ValueError("Choose a Pigment Tutor session file.")
    items=p.get("plates")
    if not isinstance(items,list) or not 1<=len(items)<=12:
        raise ValueError("A session holds 1–12 plates.")
    plates=[read_plate(q) for q in items]
    ids=[x[0] for x in plates]
    if len(set(ids))!=len(ids) or p.get("active") not in ids:
        raise ValueError("Session plate identifiers conflict.")
    validate_threshold(p.get("threshold"))
    model=p.get("model")
    if model is not None:
        validate_model(model)
        srcs=model.get("sources")
        if not isinstance(srcs,list) or not 1<=len(srcs)<=len(plates) or model.get("l2")!=REG:
            raise ValueError("Missing model provenance.")
        seen=set()
        for src in srcs:
            if not isinstance(src,dict) or src.get("id") not in ids or src["id"] in seen:
                raise ValueError("Invalid model source plate.")
            seen.add(src["id"])
            im=plates[ids.index(src["id"])][1]
            ms=labels(im.size,src.get("strokes"))
            if (src.get("pixels_sha256")!=sha(im.tobytes()) or src.get("size")!=list(im.size)
                or src.get("counts")!=[int((ms==i).sum()) for i in (1,2)]):
                raise ValueError("Model training provenance mismatch.")
        if model.get("counts")!=[sum(s["counts"][i] for s in srcs) for i in (0,1)]:
            raise ValueError("Model class counts mismatch.")
    return plates

def bootstrap():
    m=json.loads(SAMPLE.read_text())
    plates=[{"id":k,"name":name,"strokes":m["sources"][0]["strokes"] if k=="museum" else []}
            for k,(_,name) in BUILTINS.items()]
    return {"format":"pigment-tutor/1","active":"museum","threshold":.5,"model":m,"plates":plates}

def call(path,p):
    if path=="upload":
        im,tf=normalize(raw64(p.get("raw")))
        name=p.get("name","Uploaded plate")
        return {"id":"user-"+sha(im.tobytes()+str(im.size).encode()),"name":str(name)[:140],
                "strokes":[],"image":image64(im),"transform":tf}
    project=p.get("project")
    plates=read_project(project)
    if path=="validate":
        return {"valid":True}
    m=project.get("model")
    if path=="fit":
        return fit(plates,p.get("mode"),m["revision"]+1 if m else 1)
    _,im,strokes=next(x for x in plates if x[0]==project["active"])
    if m is None:
        raise ValueError("Fit the model first.")
    sc=scores(im,m)
    if path=="patches":
        return {"regions":uncertain_regions(sc,labels(im.size,strokes))}
    if path=="score":
        return {"width":im.width,"height":im.height,"score":base64.b64encode(sc.astype("<f8").tobytes()).decode()}
    if path=="export":
        images={"score":lambda:score16(sc),"mask":lambda:mask_image(sc,project["threshold"])}
        if p.get("kind") not in images:
            raise ValueError("Choose a mask or score export.")
        return {"image":image64(images[p["kind"]]())}
    raise ValueError("Unknown operation.")

class Handler(BaseHTTPRequestHandler):
    def send(self,raw,content_type,status=200):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def jsend(self,data,status=200):
        self.send(json.dumps(data,allow_nan=False).encode(),"application/json",status)
    def do_GET(self):
        path=urlsplit(self.path).path
        files={"/":("ui/index.html","text/html; charset=utf-8"),"/app.js":("ui/app.js","text/javascript"),
               "/style.css":("ui/style.css","text/css"),"/favicon.ico":("ui/favicon.svg","image/svg+xml")}
        files.update({"/plates/"+k:("assets/"+v[0],"image/png") for k,v in BUILTINS.items()})
        if path=="/api/sample":
            return self.jsend(bootstrap())
        if path not in files:
            return self.send(b"Missing resource","text/plain",404)
        f,mime=files[path]
        self.send((ROOT/f).read_bytes(),mime)
    def do_POST(self):
        try:
            if self.headers.get("Content-Type","").split(";")[0]!="application/json":
                raise ValueError("JSON request required.")
            if self.headers.get("Origin") not in (None,"http://"+self.headers.get("Host","")):
                raise ValueError("Open the local editor to use this API.")
            n=int(self.headers.get("Content-Length",0))
            if not 0<n<=32_000_000:
                raise ValueError("Session exceeds 32 MB or is empty.")
            p=json.loads(self.rfile.read(n))
            if not isinstance(p,dict):
                raise ValueError("Expected a request object.")
            self.jsend(call(self.path.removeprefix("/api/"),p))
        except (ValueError,TypeError,KeyError,OverflowError) as e:
            self.jsend({"error":str(e)},400)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Local sparse brush segmentation editor")
    parser.add_argument("--port",type=int,default=8712)
    port=parser.parse_args().port
    print(f"Pigment Tutor is serving http://127.0.0.1:{port}/",flush=True)
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
