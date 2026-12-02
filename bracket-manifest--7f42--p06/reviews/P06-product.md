# P06 · 曝光包围清单独立产品实测

**修订版通过。** 初审发现来自不同机身的照片能错误进入同一完整组，以及容差端点漏配。两项均在修订版用原反例复验。

独立任务 `/root/review_literature/P06-product`，初审 `0a11245818165429c182687d71901cd033eea46a`，修订版 `b32d9d84f2f0ecbd57ff35ee0137105dc9ded009`。Linux x86_64，Python 3.12.14、Pillow 13.0.0。分别在 `/tmp/preflight-lit-9580`、`/tmp/preflight-lit-corrected` 私有副本运行。

## 输入、交班与恢复

- 在项目目录运行 `python3 -B -m unittest discover -s tests -v`，两个版本均 13/13。实际运行 `python3 bracket_manifest.py examples/captures --pattern=-2,0,2 -o manifest.json`，返回 1。重新解析 JSON 得 15 张各出现一次、2 个完整组、9 张待复核。Merge 输入分别为 [Z7.jpg, Z9.jpg, Z1.jpg] 和 [meter-0.tif, meter-1.tif, meter-2.tif]；后者使用设置推断 EV。文件与保存的 evidence/manifest.json 完全相同。
- 对 3 个补偿标签变化但实际曝光固定的 JPEG，从 stdout 读取 JSON，返回 1，组因 settings_disagree_with_bias 待复核。用非法重复模式向已有 manifest.json 写报告，返回 2，已有字节原样保留。用合法的 conflict 输入向同一路径写报告，得到 3 张待复核；重新运行原 15 张输入，又得到逐字节相同的原输出。
- 新的磁盘 JPEG 夹具通过 Pillow 写入独立嵌套 Exif IFD。六张文件名逆序、中心优先 `--pattern=0,-2,2` 拍摄，按给定顺序输出两组，返回 0。每组文件名按真实时间逆字典序，未靠名称恢复。命令 `python3 /tmp/preflight-lit-corrected/p06_fixture.py`，测试样本含 make/model、可缺失 serial、DateTimeOriginal、SRATIONAL ExposureBiasValue。

## 异议与闭环

1. **高。** 原码只用有 serial 的记录核对操作者的 `--single-camera` 声明。三个都缺序列号的文件依次标记 Canon EOS R5/−2、Canon EOS R5/0、Nikon Z6/+2，返回 0 并生成一个完整组，下游可误合并。修订后对同输入返回 2，报告错误为 tagged camera_make values 冲突。随机生成的同机六帧正常。
2. **中。** 模式 −2,0,2、容差 0.12 时，精确 EXIF 有理数 −212/100 应归入 −2 档。初审将它单独标 unexpected_offset，并把其余两张标缺档。修订后完整三张正常归为一组，返回 0。

Adobe 明确要求每个包围组张数及曝光级差模式一致，Hugin 允许调整堆栈顺序及归属。该工具只交付有序路径；相机移动、同一拍摄视野、重影和 RAW 实拍不在本次检查内。EXIF 字段读取已用磁盘 JPEG/TIFF 和实际 Pillow 解析验证。[Lightroom Classic](https://helpx.adobe.com/lightroom-classic/desktop/process-and-develop-photos/panorama.html) · [Hugin Photos](https://wiki.panotools.org/Hugin_Photos_tab) · [Pillow ExifTags](https://pillow.readthedocs.io/en/stable/reference/ExifTags.html)

## 额外样本复现

在新临时目录放置该项目副本（目录名保留 p06 结尾），把以下代码保存为同层 fixture.py，再运行 `python3 fixture.py`。

```python
from PIL import Image,TiffImagePlugin as T
from pathlib import Path
import subprocess,sys,json
base=Path(__file__).parent
root=base/'p06-control';root.mkdir(exist_ok=True)
app=next(base.glob('*p06'))/'bracket_manifest.py'
def jpg(batch,name,make,model,serial,t,ev):
    path=root/batch/(name+'.jpg');path.parent.mkdir(exist_ok=True)
    exif=Image.Exif();exif[271]=make;exif[272]=model
    i={36867:f'2025:10:05 12:01:{t:02d}',37380:T.IFDRational(*ev)}
    if serial:i[42033]=serial
    exif[34665]=i
    Image.new('RGB',(8,8),'gray').save(path,exif=exif.tobytes())
def run(batch,*options):
    output=root/(batch+'.json')
    proc=subprocess.run([sys.executable,str(app),str(root/batch),*options,'-o',str(output)],capture_output=True,text=True)
    print(batch,'exit',proc.returncode,proc.stderr.strip())
    if output.exists():
        v=json.loads(output.read_text()); print([(r['paths'],r['status'],r['reasons']) for r in v['groups']])
for t,value in enumerate([(-212,100),(0,1),(2,1)]):
    jpg('edge','file'+str(5-t),'Nikon','Z6','110',t,value)
for t,(make,model,ev) in enumerate([('Canon','EOS R5',-2),('Canon','EOS R5',0),('Nikon','Z6',2)]):
    jpg('mixed','file'+str(t),make,model,None,t,(ev,1))
for t,ev in enumerate([0,-2,2,0,-2,2]):
    jpg('order','file'+str(7-t),'Nikon','Z6','200',t,(ev,1))
run('edge')
run('mixed','--single-camera','only')
run('order','--pattern=0,-2,2')

```
