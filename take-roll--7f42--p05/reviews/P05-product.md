# P05 · 声场交班单独立产品实测

**复验通过。** 素材、声道、诊断和来源四张表能完成双机同名文件的交班。最初版本规范化了自由文本首尾空白；修订版已逐字符保留复核样本中的原备注。

独立任务 `/root/review_literature/P05-product`，初审 `0a11245818165429c182687d71901cd033eea46a`，复验 `2b2e51fe0de57c4a7e241f453fa7fd253eacadc7`。样本及输出均在 `/tmp/preflight-lit-9580` 或 `/tmp/preflight-lit-corrected` 的私有副本，未修改冻结源。Linux x86_64，Python 3.12.14，外部对照为本机 ffprobe 及 SciPy 1.17.0，后者仅供应额外测试输入。

- 在副本运行 `python3 -Bm unittest discover -s tests -v`，两个版本均 10/10。重新生成双机日录音、以目录调用 `take_roll.py`，返回 1，2 个完好、1 个需检查、1 个损坏。四张输出与附带示例逐字节相符。对 A 机文件运行 ffprobe，得到 48,000 Hz、双声道 s16le、6,000 帧。CSV 场/条为 12B/03，Boom 属于文件声道 1、输入 4。另一台同名文件仍有独立路径。
- 额外造文件 `python3 /tmp/preflight-lit-corrected/p05_fixture.py`。两台同名 `.WAVE` 包含 12 kHz、24 位双声道、奇数字节 JUNK、先 data 后 fmt 及末尾 UTF-8 iXML。第一台两条 TRACK 按文件声道 2、1 的乱序写入，第二台两个 TRACK 都声称声道 1。有逗号、引号、汉字、前后空格和嵌入换行的 NOTE。另放一条坏头及三条直接复制自 SciPy 测试集的 WAV。CLI 完整处理六个文件并返回 1。新表重读后第一台有 1,000 帧、时长 1/12 秒、两路依次为 (3,Boom)、(6,送话)；第二台声道归属均空且诊断 TRACK_COLLISION、TRACK_MISSING。两条结构一致的第三方样本分别为 8 kHz 下 800 帧双声道及 5 帧三声道，帧数与 SciPy 相符。第三条尽管 SciPy 可解码，RIFF 声明端点实为 17,708，data/实际文件结束在 17,720；本工具保守标错有据。
- 使用 csv.DictReader 以 utf-8-sig 重开四张表，来源表能追溯轨道在 XML 中的顺序。初审时 NOTE 原始括号内的空格消失（有意义的原素材文本保真缺陷，低严重度）。修订后素材表及 sources 表逐字符保存了原有的两个空格和内部换行。再次对同输出路径运行，返回 2，输出摘要未动；单独只处理完整第一台并使用新的报告目录，返回 0。
- 核对了 Wave Agent 声报字段、iXML 设备实现中的两个轨号字段及 EBU 采样计时定义。实际交付是可重开的只读 CSV，来源列和 UTF-8 导入说明可支持下游核对。此验收没有检查商业录音机实录、Avid 导入或真实 SMPTE 帧率。[Wave Agent 手册第 23 页](https://cdn.sounddevices.com/wp-content/uploads/2019/04/waveagent_en.pdf#page=23) · [4MinX 实现表](https://www.aeta-audio.com/downloads/legacy/4minx/AETA_4MinX_iXML_Implementation.pdf) · [EBU Tech 3285](https://tech.ebu.ch/docs/tech/tech3285.pdf)

## 额外样本复现

在新临时目录放置该项目副本（目录名保留 p05 结尾），把以下代码保存为同层 fixture.py，再运行 `python3 fixture.py`。

```python
from pathlib import Path
import struct,csv,subprocess,sys,hashlib
from scipy.io import wavfile
import scipy
base=Path(__file__).parent; d=base/'p05-fresh'; d.mkdir(exist_ok=True)
for p in ('One','Two'): (d/p).mkdir(exist_ok=True)
def ck(tag,data): return tag+struct.pack('<I',len(data))+data+b'\0'*(len(data)%2)
def wav(path,xml):
    fmt=struct.pack('<HHIIHH',1,2,12000,72000,6,24)
    parts=b'WAVE'+ck(b'JUNK',b'abc')+ck(b'data',bytes(6000))+ck(b'fmt ',fmt)+ck(b'iXML',xml.encode())
    path.write_bytes(b'RIFF'+struct.pack('<I',len(parts))+parts)
xml='''<BWFXML><SCENE>001B</SCENE><TAKE>07</TAKE><NOTE> 拍门, "slow"
二次 </NOTE><TRACK_LIST><TRACK_COUNT>2</TRACK_COUNT><TRACK><CHANNEL_INDEX>6</CHANNEL_INDEX><INTERLEAVE_INDEX>2</INTERLEAVE_INDEX><NAME>送话</NAME></TRACK><TRACK><CHANNEL_INDEX>3</CHANNEL_INDEX><INTERLEAVE_INDEX>1</INTERLEAVE_INDEX><NAME>Boom</NAME></TRACK></TRACK_LIST></BWFXML>'''
wav(d/'One'/'A.WAVE',xml);wav(d/'Two'/'A.WAVE',xml.replace('<INTERLEAVE_INDEX>2','<INTERLEAVE_INDEX>1'))
(d/'bad.wav').write_bytes(b'X'*10)
sd=Path(scipy.__file__).parent/'io/tests/data'
for n in ['test-44100Hz-le-1ch-4bytes.wav','test-8000Hz-le-3ch-5S-24bit.wav','test-8000Hz-le-2ch-1byteu.wav']:
    f=sd/n;(d/n).write_bytes(f.read_bytes());rate,data=wavfile.read(f);print(n,'scipy',rate,data.shape)
out=base/'p05-new-report';app=next(base.glob('*p05'))/'take_roll.py'
def run(args):
    proc=subprocess.run([sys.executable,str(app),*map(str,args)],capture_output=True,text=True)
    print(proc.returncode,proc.stdout.strip(),proc.stderr.strip());return proc.returncode
assert run((d,out))==1
def read(name):
    with (out/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
for r in read('clips'): print(r['file'],r['status'],r['frames'],r['duration_fraction'],repr(r['note']))
print('channels',[(r['file'],r['file_channel'],r['recorder_input'],r['name']) for r in read('channels') if 'A.WAVE' in r['file']]);print('source notes',[repr(r['value']) for r in read('sources') if r['field']=='note'])
h=hashlib.sha256((out/'clips.csv').read_bytes()).hexdigest()
assert run((d,out))==2 and h==hashlib.sha256((out/'clips.csv').read_bytes()).hexdigest()
assert run((d/'One',base/'p05-clean-report'))==0

```
