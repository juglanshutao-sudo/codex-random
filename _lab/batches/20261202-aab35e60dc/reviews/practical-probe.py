"""Independent V1 black-box evidence. Run Python 3 review.py [batch checkout root]."""
from pathlib import Path
import json, subprocess, sys, tempfile, wave, zipfile, unicodedata
from xml.etree import ElementTree as ET
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
def pj(n):
    return next(ROOT.glob("*--aab35e--p"+n))
def run(n,args,code):
    q = subprocess.run(args,cwd=pj(n),text=True,capture_output=True)
    assert q.returncode==code,(n,args,q.returncode,q.stdout[-500:],q.stderr[-800:])
    return q
def out(case, **data): print("INDEPENDENT-"+case, json.dumps(data,ensure_ascii=False),flush=True)
def put(path,obj): path.write_text(json.dumps(obj,ensure_ascii=False),encoding="utf-8")
def p05(d):
    ident = "f723e48c-5607-4b50-b94d-ca462204b66e"
    view = "79049b57-b765-43aa-9c3a-ca969391880b"
    def build(name,folder,status,bytes_):
        p=d/name
        with zipfile.ZipFile(p,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("bcf.version",'<Version VersionId="3.0"/>')
            z.writestr("extensions.xml","<Extensions/>")
            z.writestr(folder+"markup.bcf",f'<Markup><Topic Guid="{ident}" TopicType="Issue" TopicStatus="{status}"><Title>Door</Title><CreationDate>2024-10-11T00:00:00Z</CreationDate><CreationAuthor>example</CreationAuthor><AssignedTo>LIN</AssignedTo><Viewpoints><ViewPoint Guid="{view}"><Snapshot>photo.png</Snapshot></ViewPoint></Viewpoints></Topic></Markup>')
            z.writestr(folder+"photo.png",bytes_)
        return p
    a=build("a.bcf",ident+"/","open",b"a")
    b=build("b.bcf",ident+"/","recheck",b"b")
    c=build("orphan.bcf","","recheck",b"b")
    def compare(new,label):
        o=d/label
        run("05",[sys.executable,"-m","bcf_rounds",str(a),str(new),"--owner","lin","--out",str(o)],0)
        return json.loads((o/"changes.json").read_text())
    normal=compare(b,"normal")
    assert [(r["kind"],r["field"]) for r in normal["changes"]]==[("topic_field","status"),("file_content_changed","snapshot")]
    misplaced=compare(c,"misplaced")
    out("P05",normal=[x["kind"] for x in normal["changes"]],misplaced_new_topic_count=misplaced["new_topic_count"],misplaced_changes=[x["kind"] for x in misplaced["changes"]],misplaced_findings=misplaced["findings"])
def p06(d):
    lib=d/"sfz";lib.mkdir()
    entry=lib/"Duo.sfz"; entry.write_text('#include "split.sfz"\n',encoding="utf-8")
    split=lib/"split.sfz";split.write_text('<region> sample="Café.wav" key=50\n<region> sample="Cafe\u0301.wav" key=55\n',encoding="utf-8")
    names=["Café.wav","Cafe\u0301.wav"]
    def save(n,byte):
        with wave.open(str(lib/n),'wb') as f:
            f.setparams((1,1,8000,0,'NONE','not compressed'));f.writeframes(bytes([byte])*32)
    save(names[0],80)
    bad=run("06",[sys.executable,"sfzpack.py","scan",str(lib),"Duo.sfz"],1)
    assert "split.sfz:2" in bad.stderr,bad.stderr
    save(names[1],120)
    assert len(list(lib.glob("*.wav")))==2
    z=d/"independent.zip";run("06",[sys.executable,"sfzpack.py","pack",str(lib),"Duo.sfz",str(z)],0)
    q=run("06",[sys.executable,"sfzpack.py","check",str(z)],0)
    with zipfile.ZipFile(z) as zb:
        manifest=json.loads(zb.read("manifest.json"))
    chosen=[r for r in manifest["files"] if "sample" in r["roles"]]
    assert len(chosen)==2 and len({r["sha256"] for r in chosen})==2
    out("P06",missing=bad.stderr.strip(),check=q.stdout.strip(),two_distinct_hashes=True,distinct_NFC_names=len({unicodedata.normalize("NFC",r["path"]) for r in chosen}))
def p07(d):
    profile="p7-r1"; path=d/"leaf.json"; mask=d/"field.pbm"
    mask.write_text("P1\n2 2\n11\n01\n")
    job=dict(schema=1,vat="Independent",profile=dict(id=profile,fiber_batch="trial",additives="none",press_dry="same"),
             trial=dict(id="t",profile=profile,length_cm=5,width_cm=8,thickness_mm=0.2,dry_g=0.4),
             stock=dict(id="b",profile=profile,dry_g_per_ml=0.008),
             balance=dict(id="ret",profile=profile,fed_dry_g=1.25,recovered_dry_g=1.0),
             frame=dict(x=0,y=0,w=2,h=2,width_cm=4,height_cm=6,check_x=dict(pixels=1,length_cm=2,tolerance_cm=0),check_y=dict(pixels=1,length_cm=3,tolerance_cm=0)),
             layout_note="Desk operator declared disjoint placement",leaves=[])
    def leaf(k):return dict(id=k,profile=profile,mask="field.pbm",target_mm=0.2,review=dict(by="R",note="checked grid"))
    job["leaves"]=[leaf("One")];put(path,job)
    def issue():return json.loads(run("07",["node","leafcast.cjs","issue",str(path),"--by","R","--format","json"],0).stdout)
    first=issue();assert abs(first["total"]["stock_ml"]-28.125)<1e-10
    job["leaves"].append(leaf("Two"));put(path,job);double=issue()
    assert double["total"]["loss_cm2"]==36 and abs(double["total"]["stock_ml"]-56.25)<1e-10
    job["leaves"][1]["area_check"]=dict(method="grid",cm2=1,tolerance_cm2=0);put(path,job)
    e=run("07",["node","leafcast.cjs","issue",str(path),"--by","R","--format","json"],2)
    out("P07",single_ml=first["total"]["stock_ml"],two_leaf_status=double["status"],frame_cm2=24,two_leaf_loss_cm2=36,two_leaf_ml=double["total"]["stock_ml"],bad_measure=e.stderr.strip())
def p08(d):
    j=json.loads((pj("08")/"examples/aci.json").read_text())
    j.update(mass_unit="kg",case_id="Reviewer",max_sample_age_minutes=None)
    j["recipes"]=[dict(id="I",effective_water="14",bins=[dict(bin="A",ssd_mass="103",absorption_pct="3")])]
    def stamp(hour):return f"2024-10-11T{hour:02}:00:00Z"
    def sample(name,rate,m,e,r,end):
        return dict(id=name,bin="A",total_moisture_pct=rate,sampled_at=stamp(m),effective_at=stamp(e),released_at=stamp(r),valid_until=stamp(end))
    j["samples"]=[sample("expired-before-release","8",0,1,3,2),sample("usable","5",4,4,4,9)]
    j["batches"]=[dict(id="B"+str(h),recipe="I",batched_at=stamp(h),scale="1.5") for h in (0,3,4)]
    p=d/"batch.json";put(p,j)
    data=json.loads(run("08",["node","batchwater.cjs",str(p)],3).stdout)["batches"]
    assert [b["bins"][0]["match"] for b in data]==["UNCOVERED","EXPIRED","MATCH"]
    good=data[2];assert good["meter_water"]["exact"]=="18" and good["bins"][0]["wet_mass"]["exact"]=="315/2" and good["dry_residual"]["exact"]=="0"
    out("P08",next_available=data[0]["diagnostics"][0]["next_available_at"],at_that_time=data[1]["bins"][0]["match"],first_usable=stamp(4),wet=good["bins"][0]["wet_mass"]["exact"],meter=good["meter_water"]["exact"],dry_residual=good["dry_residual"]["exact"],water_residual=good["effective_water_residual"]["exact"])
def p15(d):
    p=d/"p15.xml"
    def file(ref):
        p.write_text(f'<ONIXMessage release="3.0"><Product>{ref}<PublishingDetail><SalesRights><SalesRightsType>02</SalesRightsType><Territory><CountriesIncluded>NZ</CountriesIncluded></Territory></SalesRights><ROWSalesRightsType>01</ROWSalesRightsType></PublishingDetail></Product></ONIXMessage>',encoding="utf-8")
    def extract(obj):
        if isinstance(obj,list):
            for v in obj:yield from extract(v)
        elif isinstance(obj,dict):
            if "country" in obj and "status" in obj:yield obj
            else:
                for v in obj.values():yield from extract(v)
    def audit(label):
        folder=d/label
        q=subprocess.run([sys.executable,"rights.py","audit",str(p),"--countries","NZ,AU","--out",str(folder)],cwd=pj("15"),capture_output=True,text=True)
        assert (folder/"audit.json").is_file(),(q.returncode,q.stdout,q.stderr)
        return q.returncode,list(extract(json.loads((folder/"audit.json").read_text())))
    file("<RecordReference>independent</RecordReference>");rc,good=audit("good")
    assert {r["country"]:r["status"] for r in good}=={"NZ":"non_exclusive","AU":"exclusive"},good
    file("");badrc,rows=audit("missing-key")
    out("P15",valid_rc=rc,normal={r["country"]:r["status"] for r in good},missing_key_rc=badrc,missing_id_rows=[(r["country"],r["status"],r["issues"]) for r in rows])
if __name__=="__main__":
    for function in (p05,p06,p07,p08,p15):
        with tempfile.TemporaryDirectory() as temp: function(Path(temp))
