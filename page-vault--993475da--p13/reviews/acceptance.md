# Page Vault 独立验收

2026-12-01 UTC · 验收人 `/root/systems_review` · 实现作者 `/root/p13` · 初审源码 `7c4fa0455028d9ca7e45ad5366f4d1cecf09e724`。

### 用途和三个参照

本项目面向存储系统学习者。库存转移让学习者能够在同一文件上观察旧事务、中断的写入、重新打开后的代际选择和事务重放。这个价值可以用实验检验；本评审没有获得用户访谈或实际生产需求证据。

独立阅读了 bbolt 对两阶段写入及两道 fsync 的说明、WiredTiger 11.3 对叶先父后的检查点顺序和页共享的说明，以及 SQLite 关于模拟扇区丢失、部分落盘和乱序后重开的测试方法。检查本项目的 `format_pages.py`、`engine.py`、`vault.py` 和 `crash_lab.py` 对应实现。三份资料支撑机制与实验选择，外部引擎未参加本次横向跑分。[bbolt](https://github.com/etcd-io/bbolt#reading-the-source) · [WiredTiger](https://source.wiredtiger.com/11.3.0/arch-block.html) · [SQLite](https://www.sqlite.org/atomiccommit.html#testing_atomic_commit_behavior)

### 原始版本的实测结果

- Python 3.12.14。初审的 10 项作者测试通过。V0 的新数据已同步、根槽撕裂、完整根槽得到旧、旧、新值。V1 的 23 次真实子进程退出、364 个模拟持久化结果（299 前态、65 后态）重新运行后，完整 JSON 与交付文件逐字节相同。示例中半写根槽后仍是旧库存，独立进程重开重放后 A-01 = 10、B-01 = 8、B-03 消失。
- 另外通过 CLI 随机顺序插入 518 个键，树高 4。全表和六个半开范围（含空、倒置、Unicode、无左右界）与独立映射逐行相等。值覆盖了空串和 320 字节，键覆盖组合音标、预组合字符和 120 字节。五组无效事务均先准备一次正常赋值，随后因越界、空键或类型失败，完整文件字节保持相同。
- 将该树在一批内删至一个键并更新该值。在 before-pages、data-synced、half-root、root-written、root-synced 五个点让独立写进程退出（81），分别重开得到 518、518、518、1、1 行。逐行校验全部字段，重放后树高 1，删空后树高 0，再次插入成功。真实进程停止仍保留内核页缓存；软件扇区模型也不能代表设备断电实验。两根槽必须独立，已同步写入必须可靠，锁与 fsync 限定在文档明示的本地 POSIX 条件内。

### 根收缩的独立回归

按顺序插入 K000 至 K199，提交后删除 K001 至 K063，再次提交，最后删除 K064 至 K199。每一步均由不同 CLI 进程执行，在第四个进程通过 `check`、`scan` 读取。初审确认仍有唯一映射 K000 → x，但报告树高 3、3 个可达页；承诺要求根能收缩时应继续收缩，预期树高 1、1 个可达页。此前已提交并被共享的单子树根以磁盘地址表示，初审版的根收缩只继续遍历内存中的新节点。此问题影响结构和查找成本，未观察到丢失键值或提交原子性错误。

**V2 修复复验通过。** 在 `8b4f1baa8bf2ba8cc46f1fc387b72d8f66bea19b` 上原样运行本记录的两段独立实验。200 键分批删除后，重开读到 K000 → x，根页号 66、可达页数 1、树高 1。518 键、故障、输入及重放断言全部通过。11 项作者测试通过，新加回归覆盖已刷新子树；故障与示例结果逐字节等于存档。树收缩问题已经关闭。

### 复验

从项目目录运行。最后两条提取并执行独立脚本。所有写入均在临时目录中进行。

```sh
mkdir -p /tmp/systems-review-993475da
python -B v0_probe.py
python -B -m unittest -v
python -B demo.py
python -B crash_lab.py > /tmp/systems-review-993475da/crash.json
cmp evidence/crashes.json /tmp/systems-review-993475da/crash.json
sed -n '/^```python$/,/^```$/p' reviews/acceptance.md | sed '1d;$d' > /tmp/systems-review-993475da/p13.py
python -B /tmp/systems-review-993475da/p13.py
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

import hashlib, shutil, random

def vault(path,*args,ok=0,ops=None):
    a=cli("vault.py",path,*args,ok=ok,buffer=None if ops is None else json.dumps(ops))
    return json.loads(a) if not ok else None

def ordered(model):
    return [list(p) for p in sorted(model.items(),key=lambda p:p[0].encode())]

with TemporaryDirectory() as d:
    d=Path(d); base=d/"state.pv"; vault(base,"init")
    kv={f"R/{n:04}":f"bin {n%11}" for n in range(513)}
    kv.update({"é":"","e\u0301":"combining","中"*40:"界"*106+"yz","а":"Cyrillic","二":"two"})
    ops=[["put",k,v] for k,v in kv.items()]; random.Random(733).shuffle(ops)
    vault(base,"batch","-",ops=ops)
    assert vault(base,"scan")==ordered(kv)
    ranges=[(None,"R/0002"),("R/0038","R/0099"),("R/0201","R/0201"),("二",None),("é","а"),("R/0400","R/0200")]
    for lo,hi in ranges:
        args=(["--start",lo] if lo else [])+(["--stop",hi] if hi else [])
        assert vault(base,"scan",*args)==[[k,v] for k,v in ordered(kv) if (lo is None or k>=lo) and (hi is None or k<hi)]
    before=base.read_bytes()
    for invalid in (["put","中"*41,"x"],["put","ok","界"*107],["del",""],["put","ok",False],["del",None]):
        vault(base,"batch","-",ops=[["put","prelude","pending"],invalid],ok=1)
        assert base.read_bytes()==before
    state=vault(base,"check")
    height=state["slots"][state["generation"]%2]["height"]
    assert height>=4
    tx=[["del",k] for k in list(kv) if k!="é"]; tx.extend([["put","temporary","x"],["del","temporary"],["put","é","only"]])
    observations={}
    for boundary in ("before-pages","data-synced","half-root","root-written","root-synced"):
        copy=d/(boundary+".pv"); shutil.copyfile(base,copy)
        vault(copy,"batch","-","--crash-at",boundary,ops=tx,ok=81)
        rows=vault(copy,"scan")
        if boundary in ("before-pages","data-synced"):
            assert rows==ordered(kv)
        elif boundary=="root-synced":
            assert rows==[["é","only"]]
        else:
            assert rows in (ordered(kv),[["é","only"]])
        observations[boundary]=len(rows)
        vault(copy,"batch","-",ops=tx)
        assert vault(copy,"scan")==[["é","only"]]
        st=vault(copy,"check"); assert st["slots"][st["generation"]%2]["height"]==1
    vault(base,"batch","-",ops=tx)
    vault(base,"batch","-",ops=[["del","é"]]); st=vault(base,"check")
    assert st["slots"][st["generation"]%2]["height"]==0
    vault(base,"batch","-",ops=[["put","é","restored"]]); assert vault(base,"get","é")=="restored"
    print("original height, rows",height,len(kv),"phase/readable rows",observations,"invalid groups",5,"ranges",len(ranges))

with TemporaryDirectory() as d:
    path=Path(d)/"sparse.pv"; vault(path,"init")
    vault(path,"batch","-",ops=[["put",f"K{i:03}","x"] for i in range(200)])
    vault(path,"batch","-",ops=[["del",f"K{i:03}"] for i in range(1,64)])
    vault(path,"batch","-",ops=[["del",f"K{i:03}"] for i in range(64,200)])
    state=vault(path,"check"); latest=state["slots"][state["generation"]%2]
    print("staged trim after reopen",latest)
    assert vault(path,"scan")==[["K000","x"]]
    assert (latest["height"],latest["reachable_pages"])==(1,1)
```

</details>
