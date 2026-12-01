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
