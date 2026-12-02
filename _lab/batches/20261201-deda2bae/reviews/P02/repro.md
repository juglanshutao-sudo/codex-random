# P02 独立复现评审

独立评审丙（实际 task ID `/root/science_repro`，未参与该项目实现），2026-12-01 UTC。审查范围为冻结的 V1，commit `2fc75bfb49c00a89fead1aeba49bdf60d377abff`，项目 tree `7147318c79fe90299df482ad1d49f46c99694f3f`。快照同级 diff.patch 的 SHA-256 为 `7e3e88f26d51d8c46ed5fa856c41d77ab65d16e92116183855846f0f4849c275`。

运行环境为 Linux x86_64、CPython 3.12.14，实验仅用标准库。下列命令从 `/workspace/intake-deda/snapshots/P02/2fc75bfb49c0/lexicon-restarts--deda--p02` 运行，以 `dest=/tmp/independent-deda/p02` 保存独立输出，并设置 `PYTHONDONTWRITEBYTECODE=1`。

## 实跑与原始数据

```sh
{ python3 lexicon.py build examples/terms.txt "$dest/demo.lxr" --interval 3
  python3 lexicon.py get "$dest/demo.lxr" archive/telescope/A002 望远镜/目镜 archive/telescope/A004
} > "$dest/all.jsonl"
cmp "$dest/all.jsonl" evidence/demo.jsonl
python3 probe.py > "$dest/probe.txt"
cmp evidence/v0.txt "$dest/probe.txt"
python3 -m unittest -v
python3 study.py > "$dest/reproduced.csv"
diff evidence/study.csv "$dest/reproduced.csv"
```

示例生成 117 字节，6 个词，返回 1、5、null。probe 与示例的两个 cmp 均通过。两个测试通过。实验逐查询用独立排序表的序号核对，在 2 种语料 × 2 种模式 × 4 个间距中每组 4096 查，均有 2048 个命中。16 行 study.csv 逐字相同，SHA-256 为 `6cd1a73704abf87f670704e8f0d52c83fd7acd5a048bbd2a94b53a4baed6153a`。原始计量为配置聚合，固定生成器可重建查询轨迹。分层语料 k=16 的文件分别为 31,383（差分）、164,881 字节（完整），节省 80.97%。差分版 k=4、64 的平均还原字节分别为 446.342285 和 1440.251953。单字节语料 k=16 的差分版多 512 字节。

## 独立边界与工作负载反例

```python
from lexicon import build, Lexicon
for n in (3,4,5):
    words = [b'a'*n+b'b', b'a'*n+b'c']
    plain, front = (len(build(words, 2, m)) for m in (False, True))
    print(n, plain, front)
words = [f'path/{i:04}'.encode() for i in range(4096)]
for k in (4,64):
    print(k, Lexicon(build(words, k, True)).lookup(words[0]))
```

前缀 3、4、5 字节时，两个文件的长度分别为 (33,34)、(35,35)、(37,36)。差分每词多 2 字节，两词在公共前缀恰好 4 字节时打平。第二种输入只查询首词，k=4 读 11 个重启键、还原 99 字节，k=64 读 7 个、还原 63 字节，二者均准确返回 0。业务集中访问块首时，平均还原字节可以随间距增加而下降。

**判断**　支持登记 H1、H2、H3。H2 依赖所用查询分布。encoded_bytes 和 restored_bytes 是约定的逻辑流量，实验未测缓存和数据库端到端时延。
