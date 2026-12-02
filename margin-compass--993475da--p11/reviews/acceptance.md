# Margin Compass 独立验收

2026-12-01 UTC · 验收人 `/root/systems_review` · 实现作者 `/root/p11` · 评审源码 `7c4fa0455028d9ca7e45ad5366f4d1cecf09e724`。本记录的角度均为度。结论为 **通过约定的估角、人工决定和追溯导出流程**。

### 需求和参照

扫描编辑需要在 OCR 分行前看清页面倾斜，核对校正方向，保留人工选择。Tesseract 维护者说明斜行降低分行质量；OCRmyPDF 文档区分小角度纠偏和整页方向调整。两份工作流文档给出了具体情境。交接页预览里，左边的标题分隔线向右上扬，右边该线及正文均归于水平。复核与追溯是本项目对工作流的设计推断，未测量 OCR 识别率或编辑节时。[Tesseract](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html#rotation--deskewing) · [OCRmyPDF](https://ocrmypdf.readthedocs.io/en/latest/cookbook.html#correct-page-rotation)

独立阅读 Leptonica 源码的行差平方和计分方法，核对本项目的投影与局部峰值实现。另读 scikit-image 对光照不均印刷页的说明，并重放其真实图像。四份参照的检查方式是官网文档、源码和指定样本。[Leptonica](https://github.com/DanBloomberg/leptonica/blob/master/src/skew.c) · [scikit-image](https://scikit-image.org/docs/0.25.x/api/skimage.data.html#skimage.data.page)

### 运行结果

- Python 3.12.14。重训 96 页得到与交付模型逐字节一致的文件（SHA-256 `03993312e4567be9e1e47a26bfdacbb2b1fd7d51fa5d1bf8cf35785f9ccd2335`）。冻结模型重新评估 40 页，结果与交付报告逐字节一致（`ed95fa7620ee12ec337e34cfb24195485629c8e6fd7c352e1ad1a1d0a8a5f04a`）。检查了字体、版式、随机种子三者的分离和 7 项测试。
- 未纠偏、粗网格、岭回归的留出 MAE 分别为 2.6898、0.1222、0.0523。**补充对照显示，直接用未拟合的局部重心和抛物线顶点分别得到 0.04407、0.03668。** 岭回归赢过粗网格，连续峰值法在这批页面上更好。这个结果限定了模型效益的结论。已反馈作者与汇总方。
- 用 Open Sans 和一段自写正文另制 5 个已知旋转的扫描输入。5 次 CLI 均建议角度，绝对误差从 0.0122 至 0.0342，平均 0.02098。每次覆盖后重新打开 PNG，与另从原始图按真值旋转的结果逐像素一致。预览、复核和导出哈希与文件相符。透明空页必须提供理由和人工角度，重新写入源文件后旧复核无效。
- scikit-image 原图 SHA-256 为 `341a6f0a61557662b02734a9b6e56ec33a915b2c41886b97509dedf2a43b47a3`。源图建议 −0.4990，人工确认 −0.5，输出重开后估值 +0.0207。四个注入角的最大增量误差 0.0539。此图的绝对真值未知；合成留出结果不能外推到其他馆藏总体。[原图](https://raw.githubusercontent.com/scikit-image/scikit-image/v0.25.2/skimage/data/page.png)

### 复验

从项目目录运行。真实页路径换成上述上游文件的本地路径。最后两条提取本记录内的独立脚本并运行。脚本只向临时目录写入。

```sh
mkdir -p /tmp/systems-review-993475da
python -B -m unittest discover -s tests -v
python -B -m margin_compass train --out /tmp/systems-review-993475da/angle.json
python -B -m margin_compass evaluate --out /tmp/systems-review-993475da/eval.json
sha256sum model/angle.json /tmp/systems-review-993475da/angle.json evidence/holdout.json /tmp/systems-review-993475da/eval.json
python -B -m margin_compass.probe /tmp/lab993-scan/page.png --out /tmp/systems-review-993475da/real.json
python -B -c 'from margin_compass.corpus import corpus; import numpy as np; r=list(corpus("holdout","/usr/share/fonts/truetype")); print(np.mean(np.abs(np.array([v["features"] for v in r])-np.array([v["truth_deg"] for v in r])[:,None]),axis=0))'
sed -n '/^```python$/,/^```$/p' reviews/acceptance.md | sed '1d;$d' > /tmp/systems-review-993475da/p11.py
python -B /tmp/systems-review-993475da/p11.py
```

<details>
<summary>独立复验脚本</summary>

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import json, sys

def cli(*args, ok=0, buffer=None):
    p = run([sys.executable, "-B", *map(str,args)], input=buffer, text=True, capture_output=True)
    assert p.returncode == ok, (args,p.returncode,p.stderr)
    return p.stdout

from PIL import Image, ImageDraw, ImageFont, ImageChops
import hashlib
from statistics import mean

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def margin(*args, ok=0):
    answer = cli("-m","margin_compass",*args,ok=ok)
    return json.loads(answer) if not ok else None

with TemporaryDirectory() as d:
    d=Path(d)
    base=Image.new("RGB",(760,810),"white")
    font=ImageFont.truetype("/usr/share/fonts/truetype/open-sans/OpenSans-Regular.ttf",19)
    draw=ImageDraw.Draw(base)
    for i in range(22):
        draw.text((40+(i%3)*5,42+i*31),f"{i+1:02}  Between the river and the cliffs, the surveyors recorded {7*i+2} stones.",font=font,fill="#171717")
    errors=[]
    for i,angle in enumerate([-4.37,-1.23,0.,2.41,5.11]):
        src=d/f"{i}.png"; rev=d/f"r{i}"
        base.rotate(angle,Image.Resampling.BICUBIC,expand=True,fillcolor="white").save(src)
        rec=margin("inspect",src,"--out",rev)
        errors.append(abs(rec["source_skew_ccw_deg"]-angle))
        assert rec["status"]=="suggested" and errors[-1]<.25,rec
        assert digest(rev/"preview.png")==rec["preview_sha256"]
        saved=margin("export",src,rev/"review.json","--out",d/f"f{i}","--reviewer","independent","--angle",angle,"--note","known rotation")
        out=d/f"f{i}"/"corrected.png"
        with Image.open(src) as original, Image.open(out) as final:
            expected=original.rotate(-angle,Image.Resampling.BICUBIC,expand=True,fillcolor="white")
            assert final.size==expected.size and ImageChops.difference(expected,final).getbbox() is None
        assert saved["decision"]=="override" and saved["review_sha256"]==digest(rev/"review.json") and saved["output_sha256"]==digest(out)
    src=d/"blank.png"; Image.new("RGBA",(63,75),(45,27,12,0)).save(src)
    r=d/"blank-review"; rec=margin("inspect",src,"--out",r)
    assert rec["reasons"]==["insufficient_text"]
    margin("export",src,r/"review.json","--reviewer","qa","--accept","--out",d/"bad",ok=2)
    margin("export",src,r/"review.json","--reviewer","qa","--angle",0,"--out",d/"bad",ok=2)
    margin("export",src,r/"review.json","--reviewer","qa","--angle",0,"--note","transparent","--out",d/"white")
    with Image.open(d/"white"/"corrected.png") as f:
        assert f.getextrema()==((255,255),)*3
    Image.new("RGB",(63,75),"red").save(src)
    margin("export",src,r/"review.json","--reviewer","qa","--angle",0,"--note","replaced","--out",d/"bad",ok=2)
    assert not (d/"bad").exists()
    print("independent absolute errors",errors,"mean",mean(errors),"max",max(errors))
```

</details>

## V3 定版验收

2026-12-02 UTC · 独立验收人 `/root/systems_review` · 定版 `720f039e8fe67e8337e5f9b8421f900fd61f7d0a`。**通过。**

- 重跑 12 项测试、40 页逐例留出评估以及作者含 scikit-image 真实扫描页的四页回放。新 holdout 报告和定版存档字节一致（SHA-256 `4c2a2be89e79057474b079afa6ef0727d62a3d3aa4bb5a87271856346353af4d`）。模型哈希仍为 `03993312e4567be9e1e47a26bfdacbb2b1fd7d51fa5d1bf8cf35785f9ccd2335`。粗网格、重心、抛物线和岭回归的 MAE 分别为 0.1222、0.0441、0.0367、0.0523 度。本次复验关闭了初审中连续基线披露的问题。
- 独立通过公开 CLI 处理另一份四页材料。第 1 页采用相同真实扫描，第 2 至 4 页取自本机发行包 Latin Modern 的 26 页字体说明 PDF 的不同页面，其中一页施加 +2.25°。四个目录的源文件同名；按倒序提交带 UTF-8 BOM 与中文复核备注的外部 CSV。第一次更换一个源文件，分别得到 exported、error、skipped、pending。恢复后得到 already_final、exported、already_final、exported。
- 再次释放后四项均为 already_final，归档内 8 个文件哈希全部保持相同。逐像素重开验证三个 PNG 和原图旋转结果。改写已完成的跳过理由，仅该页报错，原归档八个文件仍逐字节相同。PDF 页面为栅格化的排版文件，真实扫描的原始倾角仍无标定真值。

在仓库根目录执行以下命令，从 Git 树直接提取冻结实现。复验脚本只写临时文件。

```sh
mkdir -p /tmp/systems-review-993475da/frozen11
git archive 720f039e8fe67e8337e5f9b8421f900fd61f7d0a:margin-compass--993475da--p11 | tar -x -C /tmp/systems-review-993475da/frozen11
sed -n '/^```py$/,/^```$/p' margin-compass--993475da--p11/reviews/acceptance.md | sed '1d;$d' > /tmp/systems-review-993475da/p11-v3.py
cd /tmp/systems-review-993475da/frozen11
python -B -m unittest discover -s tests -v
python -B -m margin_compass evaluate --out /tmp/systems-review-993475da/v3-eval.json
cmp evidence/holdout.json /tmp/systems-review-993475da/v3-eval.json
python -B -m margin_compass.batch_probe /tmp/lab993-scan/page.png --out /tmp/systems-review-993475da/batch-v3.json
python -B /tmp/systems-review-993475da/p11-v3.py
```

<details>
<summary>定版独立复验脚本</summary>

```py
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from PIL import Image, ImageChops
import csv, hashlib, json, sys, shutil

def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def call(*args, rc=0):
    p=run([sys.executable,"-B","-m","margin_compass",*map(str,args)],capture_output=True,text=True)
    assert p.returncode==rc,(p.returncode,p.stdout,p.stderr)
    return json.loads(p.stdout)

with TemporaryDirectory() as tmp:
    d=Path(tmp)
    doc=Path("/usr/share/texmf/doc/fonts/lm/lm-info.pdf")
    assert hashfile(doc)=="5907f59e368762a3a2858a6826aab019d0accb367f1b8cc6062d472635579fe6"
    run(["pdftoppm","-png","-f","2","-l","4","-r","82",str(doc),str(d/"doc")],check=True)
    pdfs=sorted(d.glob("doc-*.png")); assert len(pdfs)==3
    files=[]
    for i,src in enumerate([Path("/tmp/lab993-scan/page.png"),*pdfs]):
        f=d/str(i)/"page.png"; f.parent.mkdir()
        if i==1:
            with Image.open(src) as im:
                im.rotate(2.25,Image.Resampling.BICUBIC,expand=True,fillcolor="white").save(f)
        else:
            shutil.copyfile(src,f)
        files.append(f)
    q=d/"queue"; dest=d/"out"; dec=d/"编辑.csv"
    assert call("queue",*files,"--out",q)["reviewable"]==4
    with (q/"decisions.csv").open(newline="") as f:
        r=csv.DictReader(f); fields=r.fieldnames; rows=list(r)
    for i,(action,angle,note) in enumerate([("accept","",""),("override","2.25","已知旋转"),("skip","","保留原件"),("","","")]):
        rows[i].update(action=action,source_angle=angle,note=note,reviewer="外审")
    def save():
        with dec.open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fields);w.writeheader();w.writerows(reversed(rows))
    def release(rc=0):
        return [r["result"] for r in call("release",q,"--out",dest,"--decisions",dec,rc=rc)["pages"]]
    save()
    original=files[1].read_bytes(); files[1].write_bytes(files[0].read_bytes())
    first=release(1); assert first==["exported","error","skipped","pending"]
    files[1].write_bytes(original); rows[3].update(action="override",source_angle="0",note="核对版面"); save()
    second=release(); assert second==["already_final","exported","already_final","exported"]
    def archived():
        return {str(f.relative_to(dest)):hashfile(f) for f in dest.rglob("*") if f.is_file()}
    baseline=archived(); assert release()==["already_final"]*4 and archived()==baseline
    for idx in [0,1,3]:
        target=dest/f"p{idx+1:04}"; record=json.loads((target/"provenance.json").read_text())
        raster=target/"corrected.png"; assert hashfile(raster)==record["output_sha256"] and hashfile(files[idx])==record["input_sha256"]
        with Image.open(files[idx]) as src, Image.open(raster) as out:
            ref=src.convert("RGB").rotate(-record["confirmed_source_skew_ccw_deg"],Image.Resampling.BICUBIC,expand=True,fillcolor="white")
            assert ref.size==out.size and ImageChops.difference(ref,out).getbbox() is None
    rows[2]["note"]="改写"; save()
    assert release(1)==["already_final","already_final","error","already_final"] and archived()==baseline
    print("first",first,"second",second,"archive files",len(baseline),"durable outputs",3,"skips",1)
```

</details>
