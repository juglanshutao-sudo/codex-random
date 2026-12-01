# P08 最终独立复验

评审人 /root/p14 未参与 P08 登记、开发或 V1 评审。2026-12-01 从指定 V3 快照复制到独立目录。提交 db3e20573f2ea4bc2b0818059d3ea8e55a114952，项目树 b8996284c53d362146327af5958b6f78a8db9383。环境 Linux 6.18.64 x86_64，CPython 3.12.14。审阅 kinship.py 的物理行分割、匿名记录索引、收养引文解析和按家庭及家长角色匹配。

运行 `sh verify.sh`，15 项测试通过，4 项上游输入的 SHA-256 相符，6 个报告逐字节重建一致。另经真实 CLI 创建变体运行 `python3 -B kinship.py path FILE C U --json`、`audit FILE --json` 和下列公开样例。对每个成功输出自行计算原文件 SHA-256，按原字节的 CRLF、CR 或 LF 将返回的每一条原文与编号逐一核对。以下结果来自本次独立运行。

## V1 三项反例

1. 在 mixed.ged 的第 5 行后插入含 U+2028 的一条 NOTE。分别以 CR、LF、CRLF 重写整份文件，三次均能查询 C→U，原边和引文的全部行号精确增加 1。格式依据为 GEDCOM 7 第 1.3 节 EOL 语法，xref 可省略。 [FamilySearch 原始规范](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html)
2. 第 12 行分别改为指向现有 INDI @T@ 和缺失的 @UNKNOWN@。两次均保留长度 1、ADOPTED 的亲子边，成功解析的引文列表为空，诊断分别是 citation_wrong_type 和 citation_unresolved，准确给出第 12 行原句。
3. 在原末尾追加无 xref 的 INDI（第 43 行）和 FAM（第 45 行）。audit 得到 8 人、3 个家庭，并按物理行列出两匿名记录。C→U 边与此前字典完全相同。

## V3 引文与可追溯性

对 examples/adoption-sources.ged 从 C 单独查询 A、B、D、E。A 属于 @F1@、UNSPECIFIED，无收养来源；其余三个输出为下表。七个行号依次说明事件、所指家庭、所指家长、来源指针、页、来源记录及题名，均直接核对原文件。@BAD@ 位于第 18 行，产生一次全局诊断，没有进入任何已解析引文。

| 家长 | 家庭 | 引文 | 页 | 原文行 |
| --- | --- | --- | --- | --- |
| B | @F1@ | @S1@ | 5 | 8,9,10,11,12,41,42 |
| D | @F2@ | @S2@ | 8 | 13,14,15,16,17,43,44 |
| E | @F2@ | @S3@ | 12 | 20,21,22,23,24,45,46 |

`python3 -B kinship.py path examples/upstream/remarriage2.ged I1 I2 --limit 1 --json` 返回两条一步路径，展开一条，第 7、13、21、22 行给出互指，truncated 为 true。收养多家庭变体是项目的虚构回归样本，复婚数据来自发布方的交换测试文件。[官方复婚样例固定提交](https://github.com/FamilySearch/GEDCOM.io/blob/d56ab29d7fc5d7ebdf6c236b80581224283808a9/testfiles/gedcom70/remarriage2.ged)

## 错误路径与判定

分别送入非法 UTF-8、第二行层级跳跃、第二行重复 @A@ 的文件，以及不存在个体、零展示上限的查询，均退出 2；标准输出为空，无 traceback。错误流分别指示位置 14 的 0xff、第 2 行 invalid level、第 2 行 ambiguous identifier、unknown individual @NOPE@、--limit must be positive。

判定：V1 三项反例和 V3 按家庭、家长与来源归属的可追溯性通过。结论覆盖本工具支持的 GEDCOM 子集及原文核对；输出的来源指针本身不能证明档案内容为真。

## 可重跑的独立检查

在快照独立副本根目录保存为 independent.py，运行 `python3 -B independent.py`。

```python
import hashlib,json,re,subprocess,sys
from pathlib import Path

def run(*args, rc=0):
    proc=subprocess.run([sys.executable,'-B','kinship.py',*args,'--json'],capture_output=True,text=True)
    assert proc.returncode==rc,(args,proc.stderr,proc.stdout)
    if rc:
        assert not proc.stdout and 'Traceback' not in proc.stderr
        return proc.stderr.strip()
    result=json.loads(proc.stdout)
    path=Path(args[1])
    data=path.read_bytes()
    assert result['sha256']==hashlib.sha256(data).hexdigest()
    lines=re.split(b'\r\n|\r|\n',data)
    for row in result['diagnostics']:
        assert row['text']==lines[row['line']-1].decode()
    for route in result.get('paths',[]):
        for edge in route:
            for doc in [edge]+edge['citations']:
                for row in doc['evidence']:
                    assert row['text']==lines[row['line']-1].decode()
    return result

p=Path('examples/mixed.ged')
mixed=p.read_text()
base=run('path',p,'C','U')['paths'][0][0]
b=mixed.replace('1 NAME Lan /Wu/', '1 NAME Lan /Wu/\n1 NOTE first\u2028second')
for eol in ('\r','\n','\r\n'):
    Path('physical.ged').write_bytes(b.replace('\n',eol).encode())
    r=run('path','physical.ged','C','U')
    edge=r['paths'][0][0]
    assert not r['diagnostics'] and edge['pedigree']=='ADOPTED'
    for x,y in [(base,edge),(base['citations'][0],edge['citations'][0])]:
        assert [(v['text'],v['line']+1) for v in x['evidence']]==[(v['text'],v['line']) for v in y['evidence']]
print('U+2028 / CR, LF, CRLF: 3 valid; all source line positions moved exactly +1')
for target,kind in [('@T@','citation_wrong_type'),('@UNKNOWN@','citation_unresolved')]:
    Path('reference.ged').write_text(mixed.replace('2 SOUR @S@','2 SOUR '+target))
    r=run('path','reference.ged','C','U')
    edge=r['paths'][0][0]
    assert r['distance']==1 and edge['pedigree']=='ADOPTED' and not edge['citations']
    issues=r['diagnostics']
    assert [(i['line'],i['code']) for i in issues]==[(12,kind)]
    print(target,issues[0],'relationship retained')
Path('anonymous.ged').write_text(mixed.replace('0 TRLR','0 INDI\n1 NAME No /Links/\n0 FAM\n0 TRLR'))
r=run('audit','anonymous.ged')
assert (r['people'],r['families'])==(8,3)
assert [(p['line'],p['tag']) for p in r['anonymous_records']]==[(43,'INDI'),(45,'FAM')]
assert run('path','anonymous.ged','C','U')['paths'][0][0]==base
print('anonymous INDI at 43 and FAM at 45: counts',r['people'],r['families'],'C→U unchanged')
f='examples/adoption-sources.ged'
for end,source,page,lines in [('A',None,None,[]),('B','@S1@','5',[8,9,10,11,12,41,42]),
                             ('D','@S2@','8',[13,14,15,16,17,43,44]),('E','@S3@','12',[20,21,22,23,24,45,46])]:
    r=run('path',f,'C',end)
    edge=r['paths'][0][0]
    docs=edge['citations']
    assert [(d['source'],d['page'],[row['line'] for row in d['evidence']]) for d in docs] == ([(source,page,lines)] if source else [])
    assert edge['pedigree']==('ADOPTED' if source else 'UNSPECIFIED')
    assert [(v['line'],v['code']) for v in r['diagnostics']]==[(18,'citation_unresolved')]
    print('C→'+end,edge['family'],edge['pedigree'],source,page,lines)
r=run('path','examples/upstream/remarriage2.ged','I1','I2','--limit','1')
assert r['truncated'] and r['total_paths']==2 and r['distance']==1
assert [v['line'] for v in r['paths'][0][0]['evidence']]==[7,13,21,22]
print('upstream remarriage: 2 paths, displayed 1; lines 7,13,21,22')
for file,data in [('badbytes.ged',b'0 HEAD\n1 NOTE \xff\n'),('jump.ged',b'0 HEAD\n3 NOTE jump\n'),('dup.ged',b'0 @A@ INDI\n0 @A@ INDI\n')]:
    Path(file).write_bytes(data)
    print('error/2:',run('audit',file,rc=2))
for end,limit in [('NOPE','1'),('U','0')]:
    print('error/2:',run('path','examples/mixed.ged','C',end,'--limit',limit,rc=2))
```

## 发布包变更后的独立签字

/root/p14 于 2026-12-01 在另一干净副本复验发布快照 05d83946401832eacf6ee54943780e851b8a6d6a，树 4e75935852c32bae761aa4733326cab9b9e7fa0b。与上述 db3e2057 已验版逐字比较，两版 kinship.py 的 SHA-256 同为 eeb5eec882595e391af54f990e1ab451fac5d6439b348242b0809feed4b225d5。以下补签更新样本和打包结论。

1. 逐一遍历冻结树的 46 个文件，核对路径和文件内容 SHA-256，未命中两份 FamilySearch 原件的文件名或原件哈希。`git ls-tree 05d83946:kinship-trail--2791--p08/examples/upstream` 仅列 LICENSE、pedi-1.ged、xref-case.ged。后两份依 gedcom7code 上游的 Unlicense 随包。[许可原文](https://github.com/gedcom7code/test-files/blob/4418c40978bdf9e56bbf612558548d670c590816/LICENSE)
2. 对此次独立验收的 Python 进程及其子进程注入审计钩子，阻断 socket 连接、域名解析和数据报发送。预先尝试 getaddrinfo 确认钩子触发，再运行 `sh verify.sh`。15 项测试通过，随包核对 pedi-1.ged、xref-case.ged、harbor.ged 三个哈希，六份报告完整重建。
3. 运行 `python3 -B kinship.py path examples/harbor.ged LIN JO --json`。对实际数据流计算 SHA-256 为 d6f45f75bc67ae6e7e985b1a336227a86ec5ecbb5e59499cd0c2a9a3d3fc0923，与 CLI 输出一致。两条一步路径均为 partner。逐行对照原始字节，@HARBOR@ 的 6、12 是两位个体各指该家庭，28、29 是 HUSB @JO@、WIFE @LIN@；@QUAY@ 的 8、11 为个体端，21、22 是 WIFE @LIN@、HUSB @JO@。两组均由不同的家庭记录支持。
4. 保存在发布树外的已获官方样本用于可选复查。`python3 -B tools/check_familysearch.py --local DIR` 取得 remarriage2.ged 的 68500c3d…7f32e，分别支持 @F1@ 的 7、13、21、22 行和 @F3@ 的 9、14、33、34 行；maximal70-tree1.ged 取得 94be2a76…a7b66，支持 @F1@ 的 9、11、34、48 行。向第一份原件末尾增加一个换行再运行，工具退出 2 并报告 unexpected SHA-256 427ccbac…01955c。提供空缺目录退出 2 并报告缺少文件，两次标准输出均空。[固定官方来源](https://github.com/FamilySearch/GEDCOM.io/tree/d56ab29d7fc5d7ebdf6c236b80581224283808a9/testfiles/gedcom70)

**复验判定：发布包通过。** 官方核验本次走本地固定原件；网络下载分支未在此次补签中运行。之前的收养、匿名记录和错误处理复验结论适用于源码完全相同的新版，且离线回归再次覆盖这些行为。
