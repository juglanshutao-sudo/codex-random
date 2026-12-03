"""End-to-end verification. Requires PyMuPDF in addition to ReportLab."""
import csv
import re
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
import fitz
from coil import build, read_rows, FIELDS, TRIAL_FIELDS, TRIAL_RESULTS, PAPERS
from geometry import Coil
import math
from experiment import integrated

ROOT=Path(__file__).parent
MM=72/25.4
NS="{http://www.w3.org/2000/svg}"
TOL=.002


def near(a,b,tol=TOL):
    assert abs(a-b)<=tol,(a,b)


def verify_page(page, dims):
    w,h=dims
    near(page.rect.width/MM,w)
    near(page.rect.height/MM,h)
    lines={150:[],20:[]}
    circles=[]
    for d in page.get_drawings():
        rect=d["rect"]
        assert rect.x0>=11*MM and rect.x1<=(w-10)*MM
        assert rect.y0>=9*MM and rect.y1<=(h-8)*MM
        if len(d["items"])==1 and d["items"][0][0]=="l":
            _,a,b=d["items"][0]
            if abs(a.x/MM-15)<TOL and abs(a.y/MM-61)<TOL and abs(b.x/MM-165)<TOL:
                lines[150].append(abs(b.x-a.x)/MM)
            if abs(a.x/MM-(w-19))<TOL and abs(b.y/MM-70)<TOL and abs(a.y/MM-50)<TOL:
                lines[20].append(abs(b.y-a.y)/MM)
        if len(d["items"])==4 and all(it[0]=="c" for it in d["items"]):
            circles.append(rect.width/MM)
    for expected,actual in lines.items():
        assert len(actual)==1
        near(actual[0],expected)
    assert all(10*MM<t[0] and t[2]<(w-9)*MM for t in page.get_text("blocks"))
    return circles


def raster_check(page,dims):
    # 10 px/mm, a narrow grayscale crop around each calibration stroke.
    pix=page.get_pixmap(matrix=fitz.Matrix(10/MM,10/MM),colorspace=fitz.csGRAY)
    w,_=dims
    def ink(x,y):
        return pix.pixel(x,y)[0]<190
    xx=[x for x in range(130,1680) if any(ink(x,y) for y in (609,610))]
    yy=[y for y in range(480,721) if any(ink(x,y) for x in (round((w-19)*10)-1,round((w-19)*10)))]
    spans=((max(xx)-min(xx))/10,(max(yy)-min(yy))/10)
    near(spans[0],150,.3)
    near(spans[1],20,.3)
    return spans


def measure_cut_stops(page, root, rows):
    def endpoints(role):
        return [tuple(float(v) for v in el.attrib["points"].split()[0].split(","))
                for el in root.findall(f"{NS}polyline[@data-role='{role}']")]

    pdf_ticks = []
    for drawing in page.get_drawings():
        items = drawing["items"]
        if len(items) == 1 and items[0][0] == "l":
            _, a, b = items[0]
            if abs(a.x-b.x)<.001 and abs((b.y-a.y)/MM-4)<TOL:
                pdf_ticks.append((a.x/MM, a.y/MM))
    starts, stops = endpoints("cut-start"), endpoints("cut-stop")
    assert len(pdf_ticks)==2*len(starts)==2*len(stops)
    for i,(start,stop) in enumerate(zip(starts,stops)):
        row = rows[i]
        for point,printed in zip((start,stop),pdf_ticks[2*i:2*i+2]):
            near(point[0],printed[0])
            near(point[1],printed[1])
        text = page.get_text(clip=fitz.Rect(10*MM,(start[1]-10)*MM,120*MM,(start[1]-4)*MM))
        advance = re.search(r"Advance (\d+) x 150 mm", text)
        steps = int(advance[1]) if advance else 0
        assert re.search(r"stop",text,re.IGNORECASE),text
        near(steps*150 + stop[0]-start[0], row.coil.length)
        assert 1-TOL <= stop[0]-start[0] < 151
    return len(stops)


def check_trial_records(row, record, pdf_text, svg_text):
    if not row.trials:
        assert not any(record.get(k) for k in TRIAL_FIELDS+TRIAL_RESULTS)
        return
    for side,key,t in zip(("thin","thick"),TRIAL_FIELDS,row.trials):
        thickness = float(record[key])
        turns = float(record[side+"_turns"])
        diameter = float(record[side+"_gauge_diameter_mm"])
        near(thickness, t.thickness, 1e-10)
        # Use the exported six-decimal turn count and independent quadrature.
        curve = Coil(row.coil.length, thickness, row.coil.mandrel)
        near(integrated(curve, turns*math.tau), curve.length, .0003)
        near(2*(curve.mandrel+thickness+turns*thickness), diameter, .0001)
        for text in (pdf_text, svg_text):
            assert f"{turns:.3f} turns" in text and f"{diameter:.2f} mm gauge" in text


def verify_outputs(out,rows,paper):
    dims=PAPERS[paper]
    doc=fitz.open(out/"worksheet.pdf")
    svgs=sorted(out.glob("sheet-*.svg"))
    assert len(doc)==len(svgs)
    gauge_pdf=[]
    gauge_svg=[]
    samples=[]
    pdf_text=[]
    svg_text=[]
    checked=0
    for i,path in enumerate(svgs):
        gauge_pdf.extend(verify_page(doc[i],dims))
        root=ET.parse(path).getroot()
        assert root.attrib['width']==f'{dims[0]}mm' and root.attrib['height']==f'{dims[1]}mm'
        for c in root.findall(f"{NS}circle[@data-role='centered-gauge']"):
            gauge_svg.append(2*float(c.attrib["r"]))
        checked+=measure_cut_stops(doc[i],root,rows[checked:])
        pdf_text.append(doc[i].get_text())
        svg_text.append(" ".join(root.itertext()))
        svg=fitz.open(path)
        near(svg[0].rect.width/MM,dims[0])
        near(svg[0].rect.height/MM,dims[1])
        samples.append((raster_check(doc[i],dims),raster_check(svg[0],dims)))
    assert checked==len(gauge_pdf)==len(gauge_svg)==len(rows)
    cut=list(csv.DictReader((out/"cut-list.csv").open()))
    for r,d1,d2,record in zip(rows,gauge_pdf,gauge_svg,cut,strict=True):
        near(d1,r.radius*2)
        near(d2,r.radius*2)
        near(integrated(r.coil,r.angle),r.coil.length,.0001)
        near(float(record['subtotal_mm']),r.total)
        check_trial_records(r,record,' '.join(pdf_text),' '.join(svg_text))
    print(f"{paper}: {len(doc)} page(s), {len(rows)} recipes; raster spans X,Y mm (PDF,SVG) {samples}")
    return len(doc)


def check():
    rows=read_rows(ROOT/"examples/bench.csv")
    assert sum(r.qty for r in rows)==13
    near(sum(r.total for r in rows),2144.8)
    with tempfile.TemporaryDirectory() as temp:
        base=Path(temp)
        file=base/"list.csv"
        header=",".join(FIELDS)+"\n"
        for paper in PAPERS:
            out=base/paper
            build(ROOT/"examples/bench.csv",paper,out)
            assert verify_outputs(out,rows,paper)==1
        file.write_text(header+"Wide ring,150,0.123,49.999,1\n"+"Thin,2000,0.03,0,2\n"*4)
        out=base/"many"
        build(file,"Letter",out)
        assert verify_outputs(out,read_rows(file),"Letter")>1
        extremes = [1, 149.999, 150, 150.001, 150.999, 151, 299.999, 300.001, 2000]
        file.write_text(header+"".join(f"Stop {i},{length},0.15,1,1\n" for i,length in enumerate(extremes)))
        out_stops=base/"cut-stops"
        build(file,"A4",out_stops)
        verify_outputs(out_stops,read_rows(file),"A4")
        print("Physical stop reconstruction in PDF and SVG, mm:",extremes)
        trial_header=",".join(FIELDS+TRIAL_FIELDS)+"\n"
        failed_trials=0
        for pair in (".09,",",.3",".21,.30",".03,.03",".199,.18",".029,.25",".16,1.01"):
            file.write_text(trial_header+"Caliper,101.6,.2,.75,3,"+pair+"\n")
            try:
                build(file,"Letter",base/"trial-invalid")
            except ValueError:
                assert not (base/"trial-invalid").exists()
                failed_trials+=1
            else:
                raise AssertionError(pair)
        file.write_text(trial_header+"Caliper,101.6,.2,.75,3,.03,1\n"*5)
        out_trials=base/"trial-spread"
        build(file,"A4",out_trials)
        assert verify_outputs(out_trials,read_rows(file),"A4")==3
        print(f"Sensitivity: reconstructed lengths from both exported endpoint turn counts; "
              f"verified printed diameters, old CSVs and seven-column files; {failed_trials} invalid ranges rejected")
        bad=["","A,-1,0.1,1,1","A,100,nan,1,1","A,100,0.1,-2,1","A,100,0.1,1,1.2","A,1,0.1,1",
             "==formula,150,0.1,1,2","A,150.00001,0.2,0,2","A,1,0.1,1,1000","A,1,0.1,1,1\n"*65]
        for b in bad:
            file.write_text(header+b)
            try:
                build(file,"A4",base/"invalid")
            except ValueError:
                assert not (base/"invalid").exists()
            else:
                raise AssertionError(b)
        try:
            build(ROOT/"examples/bench.csv","A4",out)
        except ValueError:
            print("Existing output preserved; invalid inputs rejected:",len(bad))
        else:
            raise AssertionError("overwrote output")
        # A supported material combination can exceed the page's printable drawing area.
        file.write_text(header+"Big ring,2000,1,50,1\n")
        try:
            build(file,"Letter",base/"oversize")
        except ValueError as e:
            assert "too large" in str(e)
            print("Oversize ring rejected without scaling")
        else:
            raise AssertionError("oversize should fail")
    print("PASS")


if __name__ == "__main__":
    check()
