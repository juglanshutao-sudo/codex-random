# Table Reed 独立验收

2026-12-01 UTC · 验收人 `/root/systems_review` · 实现作者 `/root/p12` · 源码 `aa5539704c6b2e23a70e02ca5dbe2d7f7d7ded37`。结论为 **通过音色编辑、PCM 导出、频谱回读与离线扫描试听的验收**。

### 需求和参照

核读 Vital 使用者的单周期风琴采样导入过程。对方尝试改变声道和位深，回复解释了槽长对导入解释的影响。设计者可用本项目给出明确周期长度、合并文件 cue、独立分帧与反向频谱复验。该讨论支持具体操作痛点。[Vital 讨论](https://forum.vital.audio/t/import-single-cycle-waveforms/17631)

核对 WaveEdit 手册内的谐波编辑与帧组概念、Ableton 文档对 Raw 模式和预处理的说明、Surge XT 手册对 cue 与其它循环元数据的支持。检查方式为阅读三个产品的手册与独立解码生成物。真实 DAW 或硬件载入效果未验证。[WaveEdit](https://github.com/AndrewBelt/WaveEdit/blob/master/doc/manual.html) · [Ableton](https://help.ableton.com/hc/en-us/articles/360002719179-User-Wavetables) · [Surge XT](https://surge-synthesizer.github.io/manual-xt/index.html)

### 运行结果

- Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0。8 项作者测试通过。V0 中将 5 kHz 基频的第七谐波剔除后，13 kHz 折叠幅度从 0.30 降到 2.11 × 10⁻¹⁶。示例审计验证 17 × 1024 样本，峰值 0.829537。FFplay 通过 SDL dummy 播放完整四秒文件；未进行扬声器听感评价。
- 另制 128 点双关键帧音色，包括 +179°/−179° 的跨界相位、相反相位的第 2 谐波、带符号 DC / 原表 Nyquist、7/8/9 次谐波。在 5 帧上用 FFmpeg 解出 PCM，并和独立正弦公式计算的时间域结果逐样本比对。最大误差 0.49982 PCM24 LSB，五个独立文件均逐样本等于合并文件。独立解析的 cue 偏移为 0、128、256、384、512。
- 用 16 kHz 采样率、1 kHz 基频逆向扫描，跨越内部 8192 采样块边界。直接计算只保留 1/2/7 次谐波和 DC 的参考信号。第 8 谐波恰在 Nyquist，第 9 次会折回第 7 次；实际 16000 个样本对理论信号的最大误差仅 0.72992 PCM24 LSB。
- 用标准库另写一份无 cue 的 16 位 WAV，显式指定尺寸后回读到 DC = 0.03125、Nyquist 余弦 = 0.125、第 32 谐波幅度 = 0.0625、相位 = 0°。重建并用 FFmpeg 解码，全部采样与原始 16 位值精确相等。省略尺寸会拒绝且不写目标。以上独立检查没有遗留功能缺陷；带限承诺限于载波，动态扫描可产生调制边带。

### 复验

从项目目录运行，最后两条提取本记录内的独立脚本。需要 Python、NumPy、SciPy 和 FFmpeg/FFplay。

```sh
mkdir -p /tmp/systems-review-993475da
python -B -m unittest -v
python -B evidence/v0_probe.py
python -B table_reed.py audit examples/estuary-bank
SDL_AUDIODRIVER=dummy ffplay -v error -nodisp -autoexit examples/estuary-scan.wav
sed -n '/^```python$/,/^```$/p' reviews/acceptance.md | sed '1d;$d' > /tmp/systems-review-993475da/p12.py
python -B /tmp/systems-review-993475da/p12.py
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

import numpy as np
import struct, wave

def reed(*args,ok=0):
    return cli("table_reed.py",*args,ok=ok)

def decode(path):
    data=run(["ffmpeg","-v","error","-i",str(path),"-f","f64le","-acodec","pcm_f64le","-"],capture_output=True,check=True).stdout
    return np.frombuffer(data,dtype="<f8")

def voice(angle,t,base):
    return sum(a*np.sin(2*np.pi*h*base*t+np.deg2rad(ph)) for h,a,ph in angle)

with TemporaryDirectory() as d:
    d=Path(d)
    size=128
    recipe={"format":"table-reed/1","size":size,"name":"boundary reed","keys":[]}
    endpoints=[[[1,.18,179],[2,.13,90],[7,.11,-26],[8,.12,90],[9,.19,14]],
               [[1,.18,-179],[2,.13,-90],[7,.11,44],[8,.12,-90],[9,.19,-78]]]
    for i,angles in enumerate(endpoints):
        recipe["keys"].append({"name":str(i),"at":i,"partials":angles,"dc":.05,"nyquist_cos":-.03125})
    src=d/"recipe.json"; src.write_text(json.dumps(recipe))
    bank=d/"bank"; reed("build",src,bank,"--frames",5); reed("audit",bank)
    packed=decode(bank/"packed.wav").reshape(5,size)
    k=np.arange(size)
    targets=[voice(a,k,1/size)+.05-.03125*(-1.)**k for a in endpoints]
    expect=np.linspace(*targets,5)
    lsb=2**-23
    packed_error=float(np.max(np.abs(packed-expect))/lsb)
    assert packed_error<=.501
    for i,row in enumerate(packed):
        assert np.array_equal(row,decode(bank/"frames"/f"{i:03}.wav"))
    raw=(bank/"packed.wav").read_bytes()
    cue=raw.index(b"cue "); count=struct.unpack_from("<I",raw,cue+8)[0]
    offsets=[struct.unpack_from("<II4sIII",raw,cue+12+24*i)[-1] for i in range(count)]
    assert offsets==[0,128,256,384,512]
    scan=d/"scan.wav"
    reed("scan",bank,scan,"--rate",16000,"--hz",1000,"--seconds",1,"--from",1,"--to",0,"--fade-ms",0)
    audio=decode(scan); t=np.arange(len(audio))/16000; mix=np.linspace(1,0,len(audio))
    endpoint_audio=[voice([a for a in angles if a[0]<8],t,1000)+.05 for angles in endpoints]
    expected=(1-mix)*endpoint_audio[0]+mix*endpoint_audio[1]
    scan_error=float(np.max(np.abs(audio-expected))/lsb)
    assert scan_error<2.7,scan_error
    external=d/"external.wav"
    raw16=(1024+(-1)**k*4096+np.tile([0,2048,0,-2048],32)).astype("<i2")
    with wave.open(str(external),"wb") as f:
        f.setparams((1,2,22050,0,"NONE","not compressed")); f.writeframes(raw16.tobytes())
    imported=d/"recovered.json"; reed("import-wave",external,imported,"--size",128)
    k1=json.loads(imported.read_text())["keys"][0]
    assert k1["dc"]==1024/32768 and k1["nyquist_cos"]==4096/32768
    assert len(k1["partials"])==1 and np.allclose(k1["partials"][0],[32,2048/32768,0])
    rebuilt=d/"rebuilt"; reed("build",imported,rebuilt)
    assert np.array_equal(decode(rebuilt/"packed.wav"),raw16/32768)
    wrong=d/"bad.json"; reed("import-wave",external,wrong,ok=1); assert not wrong.exists()
    print("cue offsets",offsets,"cycle max error, PCM24 LSB",packed_error,"reverse scan max error, PCM24 LSB",scan_error,"recovered bins",k1)
```

</details>

## V3 定版验收

2026-12-02 UTC · 独立验收人 `/root/systems_review` · 定版 `fa082248674ac74600ec36a0fd690471a4e4d964`。**通过。**

- 重跑定版 16 项测试和前面的独立相位、过 Nyquist 滤除与复建实验。作者 157 → 2048 点周期对独立 sinc 参考的最大误差为 0.49895 PCM24 LSB。在随交付 A/B 音频上，FFmpeg 解码确认两段与本地重新扫描的 5 帧、9 帧结果逐样本相同，中间夹一段 0.25 秒静音。相对音色谱的 RMS 误差分别为 0.0931695 与 3.71 × 10⁻⁸ FS。
- 独立生成三帧、每周期 75 点的浮点 WAV，各帧含 DC、第 3 次谐波、具正交分量的第 32 次谐波和奇数周期的最高次第 37 谐波。缩至 64 时第 32 次只保留余弦，第 37 次剔除；扩至 256 时两者完整保留。与解析参考逐样本比较，最大误差分别为 0.49900 和 0.49964 PCM24 LSB。缩小时报告的损失 RMS 与独立计算的 0.12369317 FS 一致。
- 另制四关键帧，将短重音放在 1/8 处。以相同 223 Hz、16 kHz、1 秒、无淡入淡出分别扫描固定四帧和自动九帧版本。相对独立时域参考，两者 RMS 分别为 0.136069 与 4.016 × 10⁻⁸ FS，证实自动增加帧数保留了该重音。上述结果以解码波形衡量；实体扬声器听感及真实 DAW 导入仍未验证。

在仓库根目录执行以下命令，从 Git 树直接提取冻结实现。复验脚本只写临时文件。

```sh
mkdir -p /tmp/systems-review-993475da/frozen12
git archive fa082248674ac74600ec36a0fd690471a4e4d964:table-reed--993475da--p12 | tar -x -C /tmp/systems-review-993475da/frozen12
sed -n '/^```py$/,/^```$/p' table-reed--993475da--p12/reviews/acceptance.md | sed '1d;$d' > /tmp/systems-review-993475da/p12-v3.py
cd /tmp/systems-review-993475da/frozen12
python -B -m unittest -v
python -B evidence/verify_resize.py
python -B evidence/compare_stops.py
python -B /tmp/systems-review-993475da/p12-v3.py
```

<details>
<summary>定版独立复验脚本</summary>

```py
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run,check_output
import json,sys,re
import numpy as np
from scipy.io.wavfile import write

def cli(*args):
    return check_output([sys.executable,"-B","table_reed.py",*map(str,args)],text=True)
def pcm(p):
    return np.frombuffer(check_output(["ffmpeg","-v","error","-i",str(p),"-f","f64le","-"]),"<f8")
def root_mean_square(x):
    return float(np.sqrt(np.mean(x*x)))

with TemporaryDirectory() as tmp:
    d=Path(tmp); n=75; src=d/"odd.wav"; marks=np.arange(n)/n
    levels=[1.,.7,.4]
    def sig(t,v,full):
        a=2*np.pi*t
        basic=.04+v*(.18*np.sin(3*a+.33)+.12*np.cos(32*a))
        return basic+v*(.09*np.sin(32*a)+.15*np.cos(37*a-.5)) if full else basic
    write(src,44100,np.concatenate([sig(marks,v,True) for v in levels]))
    omitted=root_mean_square(sig(marks,1,True)-sig(marks,1,False))
    errs=[]
    for sz in (64,256):
        out=d/f"r{sz}.json"; bank=d/f"b{sz}"
        msg=cli("import-wave",src,out,"--size",75,"--target-size",sz,"--floor-db",-180)
        measure=float(re.search(r"omitted RMS ([\de.+-]+)",msg)[1]); assert abs(measure-(omitted if sz==64 else 0))<1e-7
        cli("build",out,bank,"--frames",3); x=pcm(bank/"packed.wav").reshape(3,sz)
        expect=np.array([sig(np.arange(sz)/sz,v,sz>64) for v in levels])
        err=float(np.max(np.abs(expect-x))*2**23);assert err<.501;errs.append(err)
    knots=[0,.125,.5,1]; values=[.02,.72,.11,.02]
    recipe={"format":"table-reed/1","size":128,"name":"pulse corner","keys":[{"at":k,"name":str(k),"partials":[[1,a,0]]} for k,a in zip(knots,values)]}
    src=d/"keys.json";src.write_text(json.dumps(recipe))
    scores=[]
    for tag,flags,frames in [("fixed",["--frames",4],4),("adaptive",["--max-frames",12],9)]:
        b=d/tag;cli("build",src,b,*flags);manifest=json.loads((b/"manifest.json").read_text());assert manifest["count"]==frames
        clip=d/(tag+".wav");cli("scan",b,clip,"--hz",223,"--rate",16000,"--seconds",1,"--fade-ms",0)
        t=np.arange(16000)/16000; x=pcm(clip); score=np.interp(np.arange(16000)/15999,knots,values)*np.sin(2*np.pi*223*t)
        scores.append(root_mean_square(x-score))
    assert scores[0]>.09 and scores[1]<1e-7
    print("75 to 64/256 max PCM24 LSB",errs,"omitted RMS",omitted,"4/9 frame scan RMS",scores)
```

</details>
