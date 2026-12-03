# P14 独立终验 · V3 通过

2026-12-03 UTC，评审人 /root/p13。批次给定的冻结提交为 `41a6c0d443e3fddfbcadb8754df21a60daad581f`。在 P14 项目目录执行 `sha256sum -c evidence/v3.sha256`，清单中的 10 项均吻合；清单 SHA-256 为 `f4aef0a1803f84bf70414c1b0e3945600740d58aa126afdf1d85d42e63fe08c5`。复核使用该目录的冻结文件和实际 CLI 子进程。未执行 Git 操作。

## V1 三项意见均已关闭

| 意见 | 终验操作与实际结果 |
|---|---|
| 项目身份 | 将 project.json 的 project_id、batch_id、author 对照 P14 登记的 project_id、batch_id、owner。三者分别一致，为 20261202-0f263ef70aef-P14、20261202-0f263ef70aef、/root/p14。 |
| 公开回放 | 分别用 left 与 right 生成全新凭据。replay 支持单独读取及绑定原始输入；inspect 能读取中间帧，同时验证后续编辑。旧凭据使用下列命令仍可恢复 step-limit/1 步。 |
| 文件编码 | 将 demo/two-sums.json 分别转成 UTF-16 加 BOM 和 UTF-8 加 BOM，两者均在 stderr 产生可解析的 JSON，exit 2、stdout 空。普通 UTF-8 输入成功，现行为与 README 一致。 |

## 独立验证逐端口身份

从两个算术调度的每个重写前帧、两份开放线圈调度的唯一重写前帧提取 paths。独立用多重集对照上下文线、经 binding 替换名字的规则线、每条路径的方向连续性、最终接线和闭圈增量。算术各 5 步/27 段，开放线圈各 1 步/5 段，共 12 个重写、64 个线段全部对应。算术两个输出均为 5、2。线圈样例的双边环由一段 context 和一段 rule 构成，两段共享相同无向端点，各被计数一次。开放路径为 @u → one:2 → two:1 → @v，无关 @keep—@still 保持配对。

以下独立检查可从项目根目录复现，仅用 Python 标准库调用 CLI。

```sh
PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
from collections import Counter
from pathlib import Path
import json, subprocess, sys, tempfile
def run(*a):
    return json.loads(subprocess.check_output([sys.executable, '-B', 'port_redex.py', *map(str,a)]))
def edge(a,b): return tuple(sorted([a,b]))
with tempfile.TemporaryDirectory() as d:
    for name in ('two-sums','wire-circle'):
        src = Path('demo') / (name+'.json')
        doc = json.loads(src.read_text())
        for strategy in ('left','right'):
            receipt = run(src,'--strategy',strategy)
            path = Path(d)/'saved.json'
            path.write_text(json.dumps(receipt))
            n = 0
            for i,edit in enumerate(receipt['trace']):
                frame = run('inspect',path,'--at',i,'--input',src)
                info = frame['next_rewrite']
                assert info['pair']==edit['pair'] and info['rule']==edit['rule']
                bindings = info['binding']
                assert [bindings['L'],bindings['R']]==edit['pair']
                def bind(p):
                    k,v=p.split(':')
                    return bindings[k]+':'+v
                rule = next(r for r in doc['rules'] if r['pair']==edit['rule'])
                expected = Counter(edge(bind(a),bind(b)) for a,b in rule['wires'])
                ctx = Counter(edge(*w) for w in edit['removed_wires'])
                del ctx[edge(*(v+':0' for v in edit['pair']))]
                found = {'context':Counter(),'rule':Counter()}
                joined = Counter()
                loops = 0
                for p in info['paths']:
                    s = p['segments']
                    assert all(a['to']==b['from'] for a,b in zip(s,s[1:]))
                    ends = [s[0]['from'],s[-1]['to']]
                    if ends[0]==ends[1]:
                        assert p['endpoints']==[]
                        loops+=1
                    else:
                        assert p['endpoints']==ends
                        joined[edge(*ends)]+=1
                    for leg in s:
                        found[leg['via']][edge(leg['from'],leg['to'])]+=1
                        n+=1
                assert (found['context'],found['rule'])==(ctx,expected)
                assert joined==Counter(edge(*w) for w in edit['added_wires'])
                assert loops==edit['new_loops']
            print(name,strategy,receipt['steps'],n)
PY
```

## 篡改及预算

- 将第 1 步 added_wires 的首根线改成两个相同端点，`replay` 返回 2，错误定位到 `step 1.added_wires`。
- 将第 5 步 new_loops 改为布尔值 true，`inspect --at 0` 返回 2，指明 `step 5.new_loops`。将外部原始程序 rules 数组倒序，绑定到未改凭据时返回 2，指明 `original input`。默认的自含回放只核对内部一致性；绑定外部原件可检查输入身份。
- `inspect --at 6` 在 5 步凭据上返回 2 并给出允许范围 0..5。查询不存在的开放端返回 2 并指明 frame 5。将反向 B/A 辅端接成平行两段或长通路，实测终图圈数分别为 4 和 3。两种接法保留全部四个开放端。
- 将两个零元节点替换为四个零元节点。节点预算 3 时返回 node-limit/0 步/2 节点，预算 4 时为 stuck/1 步/4 节点。另实跑 10000 步预算的循环样例，在第 2550 个完整编辑后触发 trace-limit，回放再次得到 2 节点、32 开放端、0 圈。

```sh
PYTHONDONTWRITEBYTECODE=1 python -B -m unittest -v
python -B port_redex.py replay evidence/v1-limited.json --input demo/two-sums.json --steps 1
python -B port_redex.py inspect demo/circle.receipt.json --at 0 --port @u --text
python -B port_redex.py inspect demo/left.receipt.json --at 5 --text
python -B evidence/trace_budget.py
```

全套 14 项测试通过，独立重算覆盖以上逐线段、输入绑定、移植和预算案例。本次核验适用于冻结版本的串行规则、线性端口与文档规定的输入格式。
