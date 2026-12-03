"""End-to-end checks of fresh PDFs. The oracle does not import the production geometry."""
import collections
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import fitz
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
MM=72/25.4
FRONT=[f"K{i:02}" for i in range(1,8)]+[None,None]
BACK={"long":["K03","K02","K01","K06","K05","K04",None,None,"K07"],
      "short":["K07",None,None,"K04","K05","K06","K01","K02","K03"]}
COORDS={"A":(22,25),"B":(188,25),"C":(188,272),"D":(22,272)}
MOTION=complex(1.5,-.7)
ROT=complex(math.cos(math.radians(.32)),math.sin(math.radians(.32)))
CENTER=complex(105,148.5)


def to_front(z,edge):
    return complex(210-z.real,z.imag) if edge=="long" else complex(z.real,297-z.imag)


def feed(z):
    return CENTER+ROT*(z-CENTER)+MOTION


def inside_bbox(page):
    slots=[None]*9
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines",[]):
            for span in line["spans"]:
                if "  /  K" in span["text"]:
                    x,y=[n/MM for n in span["origin"]]
                    j=round((x-15)/65)+3*round((y-26)/87)
                    assert slots[j] is None and line["dir"][0]>.99
                    slots[j]=span["text"].split()[-1]
    return slots


def card_borders(page):
    result={}
    for path in page.get_drawings():
        r=path["rect"]
        if not (58<r.width/MM<62 and 80<r.height/MM<83):
            continue
        items=path["items"]
        if items[0][0]=="re":
            points=[r.tl,r.tr,r.br,r.bl]
        else:
            assert len(items)==4 and all(item[0]=="l" for item in items)
            points=[item[1] for item in items]
        color=tuple(round(channel*255) for channel in path["color"])
        result[color]=[complex(p.x/MM,p.y/MM) for p in points]
    return result


def read_raster_dot(page, tag, edge):
    """Warp a rendered PDF region through a virtual printer and read its central component."""
    n=40  # pixels/mm
    origin=complex(*COORDS[tag])
    nominal_back=to_front(origin,edge)
    clip=fitz.Rect((nominal_back.real-10)*MM,(nominal_back.imag-10)*MM,
                   (nominal_back.real+10)*MM,(nominal_back.imag+10)*MM)
    pix=page.get_pixmap(matrix=fitz.Matrix(n/MM,n/MM),clip=clip,alpha=False)
    src=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
    # Mapping goes from each output front-view pixel to a source PDF back pixel.
    def src_pixel(i,j):
        front=origin+complex(i/n-6,j/n-6)
        before=CENTER+(front-CENTER-MOTION)/ROT
        back=to_front(before,edge)
        return back*n-complex(pix.x,pix.y)
    q=src_pixel(0,0)
    u,v=src_pixel(1,0)-q,src_pixel(0,1)-q
    image=src.transform((12*n,12*n),Image.Transform.AFFINE,
              (u.real,v.real,q.real,u.imag,v.imag,q.imag),Image.Resampling.BILINEAR)
    red=set()
    for j in range(image.height):
        for i in range(image.width):
            r,g,b=image.getpixel((i,j))
            if r-g>42 and r-b>45:
                red.add((i,j))
    while red:
        first=red.pop()
        component=[first]
        queue=collections.deque([first])
        while queue:
            i,j=queue.popleft()
            for neighbor in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                if neighbor in red:
                    red.remove(neighbor)
                    component.append(neighbor)
                    queue.append(neighbor)
        xx,yy=zip(*component)
        if .8*n<max(xx)-min(xx)<1.28*n and .8*n<max(yy)-min(yy)<1.28*n:
            return complex((sum(xx)/len(xx)+.5)/n-6,(sum(yy)/len(yy)+.5)/n-6)
    raise AssertionError("central dot missing in sampled result")


class ProofTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.base=Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def cli(self,*args,ok=True):
        result=subprocess.run([sys.executable,str(HERE/"proof.py"),*map(str,args)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0 if ok else 2,result.stderr)
        return result

    def write(self,name,data):
        path=self.base/name
        path.write_text(json.dumps(data))
        return path

    def test_render_measure_fit_and_read_corrected_art(self):
        for edge in BACK:
            out=self.base/edge
            self.cli("targets","--edge",edge,"--out",out)
            with fitz.open(out/"targets.pdf") as doc:
                self.assertEqual(len(doc),2)
                dots={tag:read_raster_dot(doc[1],tag,edge) for tag in COORDS}
            delta=max(abs(feed(complex(*COORDS[t]))-complex(*COORDS[t])-d) for t,d in dots.items())
            self.assertLess(delta,.05)
            data={"edge":edge,"source":"Rendered PDF, simulated rigid feed, 40 pixels/mm",
                  "offsets_mm":{k:[round(v.real,4),round(v.imag,4)] for k,v in dots.items()}}
            m=self.write(edge+".json",data)
            p=self.base/(edge+"-profile.json")
            self.cli("fit",m,"--out",p)
            result=json.loads(p.read_text())
            job=self.base/(edge+"-cards")
            self.cli("deck",HERE/"examples/deck.json","--profile",p,"--edge",edge,"--out",job)
            with fitz.open(job/"cards.pdf") as doc:
                self.assertEqual(len(doc),2)
                for n,(width,height) in enumerate([(210,297)]*2):
                    self.assertAlmostEqual(doc[n].rect.width/MM,width,places=3)
                    self.assertAlmostEqual(doc[n].rect.height/MM,height,places=3)
                self.assertEqual(inside_bbox(doc[0]),FRONT)
                self.assertEqual(inside_bbox(doc[1]),BACK[edge])
                front,back=map(card_borders,doc)
                self.assertEqual(len(front),7)
                self.assertEqual(set(front),set(back))
                errors=[min(abs(feed(to_front(p,edge))-q) for q in front[k]) for k in back for p in back[k]]
                self.assertLess(max(errors),.05)
            verify=self.base/(edge+"-verify")
            self.cli("targets","--edge",edge,"--profile",p,"--out",verify)
            with fitz.open(verify/"targets.pdf") as doc:
                residual=max(abs(read_raster_dot(doc[1],t,edge)) for t in COORDS)
                self.assertLess(residual,.05)
            print(f"{edge}: 1016 dpi digital target reads {data['offsets_mm']}; fit {result['center_motion_dx_dy_mm_clockwise_deg']}; "
                  f"max dot reading error {delta:.5f} mm, 28 printed border corners {max(errors):.5f} mm, fresh verification PDF {residual:.5f} mm",flush=True)

    def test_copies_paginate_and_leave_blanks(self):
        d=json.loads((HERE/"examples/deck.json").read_text())
        d["cards"][0]["copies"]=5
        path=self.write("multi.json",d)
        self.cli("deck",path,"--edge","long","--out",self.base/"out")
        with fitz.open(self.base/"out/cards.pdf") as doc:
            self.assertEqual(len(doc),4)
            self.assertEqual(inside_bbox(doc[2]),["K06","K07"]+[None]*7)
            self.assertEqual(inside_bbox(doc[3]),[None,"K07","K06"]+[None]*6)

    def test_nonrigid_warning_and_wrong_profile(self):
        example=json.loads((HERE/"examples/bench-long.json").read_text())
        example["offsets_mm"]["C"][0]+=3
        m=self.write("bend.json",example)
        p=self.base/"profile.json"
        self.cli("fit",m,"--out",p)
        result=json.loads(p.read_text())
        self.assertTrue(result["inspection_required"])
        self.assertGreater(result["max_residual_mm"],1)
        job=self.base/"out"
        self.assertIn("flip",self.cli("deck",HERE/"examples/deck.json","--profile",p,"--edge","short","--out",job,ok=False).stderr)
        self.assertFalse(job.exists())

    def test_invalid_readings_and_deck(self):
        for bad in [{"A":[0,0]},dict.fromkeys(COORDS,[float("nan"),0]),dict.fromkeys(COORDS,[0,None])]:
            p=self.write("bad.json",{"source":"bench","edge":"short","offsets_mm":bad})
            self.cli("fit",p,"--out",self.base/"p",ok=False)
            self.assertFalse((self.base/"p").exists())
        d=json.loads((HERE/"examples/deck.json").read_text())
        d["cards"][1]["id"]="K01"
        self.cli("deck",self.write("deck.json",d),"--edge","long","--out",self.base/"out",ok=False)
        self.assertFalse((self.base/"out").exists())

    def test_fit_keeps_input_existing_file_and_concurrent_winner(self):
        source=self.base/"field.json"
        source.write_bytes((HERE/"examples/bench-long.json").read_bytes())
        original=source.read_bytes()
        existing=self.base/"previous.json"
        existing.write_bytes(b"saved printer settings")
        alias=self.base/"alias.json"
        alias.symlink_to(source)
        for out in (source,existing,alias):
            self.assertIn("already exists",self.cli("fit",source,"--out",out,ok=False).stderr)
        self.assertEqual(source.read_bytes(),original)
        self.assertEqual(existing.read_bytes(),b"saved printer settings")
        self.assertTrue(alias.is_symlink())
        fresh=self.base/"new.json"
        command=[sys.executable,str(HERE/"proof.py"),"fit",str(source),"--out",str(fresh)]
        procs=[subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(2)]
        for proc in procs:
            proc.communicate()
        self.assertEqual(sorted(p.returncode for p in procs),[0,2])
        self.assertEqual(json.loads(fresh.read_text())["edge"],"long")
        self.assertEqual(source.read_bytes(),original)

    def test_own_images_keep_orientation_spacing_alpha_and_pairing(self):
        art=self.base/"art"
        art.mkdir()
        fg=Image.new("RGBA",(62,84),(0,0,0,0))
        d=ImageDraw.Draw(fg)
        for box,color in [((1,1,26,33),"red"),((35,1,60,33),"green"),((1,50,26,82),"blue")]:
            d.rectangle(box,fill=color)
        fg.save(art/"mask.png")
        # EXIF orientation 6 rotates this red upper half into the right half.
        back=Image.new("RGB",(64,40),"blue")
        ImageDraw.Draw(back).rectangle((0,0,63,19),fill="red")
        exif=Image.Exif()
        exif[274]=6
        back.save(art/"return.jpg",exif=exif,quality=98,subsampling=0)
        data={"title":"Image acceptance","cards":[{"id":"P","front_image":"art/mask.png",
                      "back_image":"art/return.jpg","copies":1}]}
        source=self.write("images.json",data)
        for edge,back_origin in [("long",(139,19.5)),("short",(9,193.5))]:
            self.cli("deck",source,"--edge",edge,"--out",self.base/edge)
            with fitz.open(self.base/edge/"cards.pdf") as doc:
                def sample(page,x,y):
                    clip=fitz.Rect((x-.2)*MM,(y-.2)*MM,(x+.2)*MM,(y+.2)*MM)
                    pix=page.get_pixmap(matrix=fitz.Matrix(3,3),clip=clip,alpha=False)
                    return pix.pixel(pix.width//2,pix.height//2)
                for x,y,expected in [(17,30,(255,0,0)),(58,30,(0,128,0)),
                                      (17,89,(0,0,255)),(58,89,(255,255,255))]:
                    self.assertLess(math.dist(sample(doc[0],x,y),expected),12)
                bx,by=back_origin
                for x,expected in [(2,(255,255,255)),(12,(0,0,255)),(49,(255,0,0)),(60,(255,255,255))]:
                    self.assertLess(math.dist(sample(doc[1],bx+x,by+40),expected),14)
                self.assertEqual(sample(doc[0],100,60),(255,255,255))
                self.assertEqual(sample(doc[1],100,60),(255,255,255))
        data["cards"][0]["front_image"]="missing.png"
        result=self.cli("deck",self.write("missing.json",data),"--edge","long","--out",self.base/"bad",ok=False)
        self.assertIn("missing.png",result.stderr)
        self.assertFalse((self.base/"bad").exists())

    def test_verification_rejected_as_baseline(self):
        data=json.loads((HERE/"examples/bench-long.json").read_text())
        data["purpose"]="verification"
        r=self.cli("fit",self.write("wrong.json",data),"--out",self.base/"p",ok=False)
        self.assertIn("baseline",r.stderr)


if __name__=="__main__":
    unittest.main(verbosity=2)
