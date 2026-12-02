# P15 字节译判台 · 额外独立反例复验

评审人 `/root/audit_replication`，2026-12-02 UTC，Linux/CPython 3.12.14。最终受审提交 `1b2b56ce7f16de72595e6c7d42c4ad3adc2af050`，对照 V1 `74a7d4e117c212f34cd4dd3b902b5afef45ab0d3`。审查仅从冻结本运行，脚本与生成结果位于临时目录。

**正式结论：通过有范围的拒识改进和原留出覆盖率声明。** 整篇误受理下降，极短混编码仍可能获受理。局部证据窗可以跨越真实切换边界，人工导出前仍须选择实际边界。

## 归档结果与来源级计数

在项目目录执行以下命令，15 项测试通过，挑战与留出 JSON 均逐字节匹配。

```sh
python3 -B -m unittest -q
python3 -B risk_study.py > /tmp/rvfin68_p15risk.json
cmp /tmp/rvfin68_p15risk.json evidence/risk-v3.json
python3 -B evaluate.py --split test --json > /tmp/rvfin68_p15hold.json
cmp /tmp/rvfin68_p15hold.json evidence/holdout-v3.json
```

342 个混合挑战例中，全文策略错误受理 162 例，双尺度策略错误受理 72 例。8 字节预算子组仍误受理 32/60。48 个保持 UTF-8 的跨语种对照均首选正确，其中 39 个获受理，局部编码警报为 0。另独立读入 240 条 GnuPG 原始译文，为每项生成该语种可无损往返的编码，按返回的每个候选标签实际作严格解码，对照已知 Unicode 全文。660 个变体均首选正确，受理 556 个且全部正确。按消息计，198 条的所有变体获受理，217 条至少有一个变体获受理。V1 与最终版本的这些计数相同。

## 受控串联的可判真值

用同一句 35 字节俄文分别制成 CP1251 和 KOI8-R 字节，分段真值由构造直接给出，再对全部八个单编码标签严格解码并核对整篇。下列四种混合文件均无一个单编码能恢复预定全文。分差为最终版整篇前两种译文之间的 bit/B。

| 构造 | V1 | 最终版 | 整篇分差 |
|---|---|---|---:|
| 5 句 CP1251 后接 3 句 KOI8-R | decided | review | 1.72195 |
| 上例两段前后互换 | decided | review | 1.74787 |
| 两种编码逐句交替，各四句 | review | review | 0.13557 |
| 5 句 CP1251 + 1 句 KOI8-R + 5 句 CP1251 | decided | review | 5.94361 |

两个单编码八句对照均正确获受理，不同语种都使用 UTF-8 的 512 字节对照也正确获受理，96 字节 ASCII 恰有八个等价标签。80 个 FF 或 CF 重复字节由 V1 的 decided 转为低信息 review，80 个 EE 仍转复核。另将 UTF-8 编码的一个“é”前置于 180 字节 CP1252 法文，最终版仍受理为等价的 CP1252/ISO-8859-1，开头成为“Ã©”。这验证了短段漏检边界。

对内部 35 字节短岛，真实异编码区间是 [175,210)，程序给出 [168,186) 与 [190,210)，两者均找到了 KOI8-R 证据。用 CLI 按建议编码导出两窗，前窗跨过 7 字节的真实边界，与构造真值相比错了 5 个字符；后窗 20 个字符全部正确。两次导出都严格等于所选范围按指定编码的解码结果。程序声明的任务为提供局部证据和人工导出；自动精确分段不在已验证能力之内。

## 独立审查代码

三个代码块可分别另存为临时 Python 文件，在冻结项目目录执行 `python3 -B 脚本路径`。第一、二段可原样在 V1 复算，末段用于具备区段导出功能的最终版。

```python
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from model import load
from verdict import analyze
models=load()
encs=sorted({p.enc for p in models})
ru="Записи журнала аудита отсутствуют. "
fr="Vérifiez les éléments sélectionnés avant d’enregistrer. "
def inspect(label,segs):
    data=b"".join(text.encode(enc) for text,enc in segs)
    known="".join(text for text,enc in segs)
    solutions=[]
    for enc in encs:
        try: result=data.decode(enc)
        except UnicodeDecodeError: continue
        if result==known: solutions.append(enc)
    report=analyze(data,models)
    print(label,len(data),solutions,report["status"],report["reason"],report.get("margin"))
    return data,report
fixtures=[
    ("single_cp",[(ru*8,"cp1251")]),
    ("single_koi",[(ru*8,"koi8-r")]),
    ("mixed_5_3",[(ru*5,"cp1251"),(ru*3,"koi8-r")]),
    ("mixed_rev",[(ru*3,"koi8-r"),(ru*5,"cp1251")]),
    ("alternating",[(ru,enc) for enc in ("cp1251","koi8-r")*4]),
    ("short_island",[(ru*5,"cp1251"),(ru,"koi8-r"),(ru*5,"cp1251")]),
    ("utf8_two_languages",[(ru*4,"utf-8"),(fr*4,"utf-8")]),
    ("ascii",[("archive entry (printed)\n"*4,"ascii")]),
]
for label,segs in fixtures:
    inspect(label,segs)
for byte in (0xff,0xee,0xcf):
    data=bytes([byte])*80
    v=analyze(data,models)
    print("repeated",hex(byte),v["status"],v["reason"],v.get("margin"))
```

```python
import json,sys
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path.cwd()))
from model import load
from verdict import analyze
profiles=load()
families={'fr':('utf-8','cp1252','iso8859-1'),'ru':('utf-8','cp1251','koi8-r'),
          'ja':('utf-8','shift_jis','euc_jp'),'zh_CN':('utf-8','gbk')}
tot=Counter()
all_decoded={}
for row in (json.loads(x) for x in Path('corpus/messages.jsonl').read_text().splitlines()):
    if row['split']!='test': continue
    original=row['text']
    accepted=[]
    for codec in families[row['lang']]:
        try: data=original.encode(codec)
        except UnicodeEncodeError: continue
        if data.decode(codec)!=original: continue
        v=analyze(data,profiles)
        good=v['status']!='review'
        got=[data.decode(c) for c in v['groups'][0]['encodings']] if v['groups'] else []
        assert len(set(got))<=1
        correct=bool(got) and got[0]==original
        accepted.append(good)
        tot['variants']+=1;tot['correct']+=correct;tot['accepted']+=good;tot['accepted_correct']+=good and correct
    if accepted:
        tot['distinct_messages']+=1
        tot['all_variants_accepted']+=all(accepted)
        tot['some_variants_accepted']+=any(accepted)
print(dict(tot))
```

```python
import json,subprocess,tempfile
from pathlib import Path
from collections import Counter
import sys
sys.path.insert(0,str(Path.cwd()))
from model import load
from verdict import analyze
p=load()
ru='Записи журнала аудита отсутствуют. '
parts=[(ru*5,'cp1251'),(ru,'koi8-r'),(ru*5,'cp1251')]
blob=b''.join(t.encode(c) for t,c in parts)
risk=analyze(blob,p)['risks']
print([(x['start'],x['end'],x['encodings']) for x in risk])
with tempfile.TemporaryDirectory() as folder:
    fp=Path(folder)/'input'
    fp.write_bytes(blob)
    for i,x in enumerate(risk):
        l,r=x['start'],x['end']
        assert max(175,l)<min(210,r) and x['encodings']==['koi8-r']
        out=Path(folder)/str(i)
        subprocess.run([sys.executable,'-B','cli.py','export',str(fp),'--encoding','koi8-r','--bytes',str(l),str(r),'--output',str(out)],check=True,capture_output=True)
        expected=(ru*11)[l:r]
        got=out.read_text()
        assert got==blob[l:r].decode('koi8-r')
        print('export',l,r,'wrong_chars',sum(a!=b for a,b in zip(expected,got)))
sample='é'.encode('utf-8')+('Vérifiez les éléments sélectionnés. '*5).encode('cp1252')
v=analyze(sample,p)
print('2-byte mixed',len(sample),v['status'],v['groups'][0]['encodings'],v['groups'][0]['preview'][:5])
```

