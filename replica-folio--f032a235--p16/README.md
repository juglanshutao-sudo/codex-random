# Replica Folio · 离线合稿

两位作者从同一份纯文本分头修改，然后用 JSON 文件交换编辑记录。即使邮件附件重复发送、增量先于底稿到达，副本仍能在收到完整历史后恢复同一份正文。开发者可以通过字符 ID 查出哪次插入留下了一个字，以及某条删除在等哪个依赖。适合短稿、小型应用和同步故障复现。

## 运行一次离线合稿

需要 Python 3.10+ 标准库。本次验证使用 Linux、Python 3.12.14。库只使用跨平台标准库，文件 CLI 使用 POSIX 的 `flock`。从本目录运行，目标目录须为新目录。

```sh
work=$(mktemp -d)
sh examples/exchange.sh "$work/draft"
cat "$work/draft/inspection.json"
```

两位作者在“甲乙”的第一个字后分别插入“林”和“梅”，又同时删除原来的“乙”。示例用三个磁盘副本执行完整同步，比较输出字节，并留下底稿、差量、合稿和检查记录。实际输出如下。

```text
before seed: 2 pending operations; version {}
after exchange: 甲梅林
integrated: {'lin': 4, 'mei': 2} | tombstones: 1
```

### 用自己的文稿

```sh
d=$(mktemp -d)
printf '港口札记\n' > "$d/source.txt"
python3 -m folio new "$d/lin.json" --actor lin --text-file "$d/source.txt"
python3 -m folio fork "$d/lin.json" "$d/mei.json" --actor mei
python3 -m folio vector "$d/lin.json" > "$d/receipt.json"
python3 -m folio insert "$d/mei.json" 2 夜班
python3 -m folio export "$d/mei.json" --since "$d/receipt.json" > "$d/update.json"
python3 -m folio import "$d/lin.json" "$d/update.json"
python3 -m folio text "$d/lin.json" > "$d/result.txt"
cat "$d/result.txt"
```

输出为“港口夜班札记”和原有换行。每一方分别执行 `vector` 并交给对方，再接收对方按此向量导出的增量，即可双向同步。初次同步也可直接 `export` 全量。若只拿得到部分日志，`inspect` 的 `pending[].waiting_for` 给出当前直接依赖的 ID，继续传递缺失日志即可。完整命令见 `python3 -m folio --help`。

同一文档的独立写入端各自使用唯一 actor。新建文档默认生成随机文档 ID。创建协作者用 `fork`，原作者重开时继续打开原快照。分别从一份旧快照延续同一个 actor 可能重复分配 ID。CLI 拒绝不同负载共用同一 ID，拒绝覆盖已有新建或分叉的目的文件。导出的 JSON 应写入单独的路径。状态保存采用同目录临时文件和原子替换，写入期间持有副本旁的 `.lock`；使用该副本时请保留锁文件。

### 嵌入库

```python
from folio import Replica

lin = Replica("harbor-diary", "lin")
lin.insert(0, "海🦦")
mei = lin.fork("mei")
mei.delete(1)
lin.insert(2, "风")
lin.receive(mei.export(lin.receipt()))
mei.receive(lin.export(mei.receipt()))
assert lin.text == mei.text == "海风"
assert lin.visible_ids() == mei.visible_ids()
reopened = Replica.restore(lin.snapshot())
assert reopened.export() == lin.export()
```

`insert(index, text)` 使用插入前的零基位置；`delete(index, count)` 删除该处开始的可见字符。每个 Unicode 标量占一个位置。换行、组合符号、肤色修饰符均保留原始编码对应的标量序列。接口拒绝超界区间、代理码点和不相容的日志。操作 ID、图结构、失败时的行为和资源边界见[格式与机制](docs/protocol.md)。

## 立项目标和参照

负责人为本批登记的 P16 replica-folio。Ink & Switch 访问写作者和编辑时记录了一个常见流程：先私下打稿，准备好后才交给协作者合并。本项目围绕文件交换交付小库、CLI、可观察的等待状态和可回放的示例，自动确定字符顺序后仍由作者判断文意。[Upwelling 用户访谈](https://www.inkandswitch.com/upwelling/)

| 公开实现 | 实际参照的行为 | 本项目的取舍与差距 |
|---|---|---|
| Yjs | 更新乱序、重复投递仍收敛，可按接收端状态向量计算差量 | 验证同样的合并性质，以人可读 JSON 保留每个标量的操作。Yjs 的二进制压缩能显著减少小操作的编码开销。[Document Updates](https://docs.yjs.dev/api/document-updates) |
| Automerge | `applyChanges` 保存待依赖的变更，后续自动整合 | 通过缺口 ID、完整历史和磁盘重开复现同一效果。这里的模型只包含一种纯文本序列，变更观察依赖主动调用 `inspect`。[applyChanges](https://automerge.org/automerge/api-docs/js/functions/applyChanges.html) |
| Loro | 双方先交换版本向量，再双向传递缺少的更新，导入可见 pending 状态 | CLI 复现此握手并允许离线中继，可将一组离线附件作为一个事务导入，分次送达的逆序操作仍可能反复扫描。Loro 还提供持续更新订阅与多种容器。[Sync tutorial](https://loro.dev/docs/tutorial/sync) |

## 验证和交付

```sh
python3 -B evidence/v0_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 python3 -m evidence.growth
```

V0 的 120 种顺序验证已删除锚点仍能承载子树。V1 的九项作者测试包括 1,200 步标量数组对照、两个六操作历史分别枚举 720 种递送顺序、三个随机种子驱动三副本交错编辑、相同 ID 冲突时批量回滚、离线增量的磁盘往返，以及四个 CLI 进程同时编辑同一快照。[迭代与实测记录](docs/iterations.md)

`folio/` 为库和 CLI，`tests/` 为自动化检查，`examples/replay/` 保存可直接导入的三个合成样例包以及可核对的预期状态，`evidence/` 保存可执行 V0、测量程序和实际输出。源码和团队原创的合成样例按 MIT 许可提供。第三方文档仅用作设计对照，运行时无需安装上述工具。[MIT 许可证](LICENSE)

新版回执在向量之外给出前缀摘要。误复制 actor 时，即使双方序号相同、常规差量原本会为空，双向导出也能提示历史分歧，并保留两份文件。带旧回执时仍可按原协议同步；要核对双方历史，请双方重新生成回执。没有等待依赖时，连续的单条新操作经依赖核对即可追加。[复验中的 CLI 输出与耗时](evidence/v2-exchange.txt)

### 一次接收多份离线附件

把同一文档的底稿和差量交给一个 import，可在一个锁和一次快照发布中完成。该命令可以直接运行，所有示例文件随项目提供。

```sh
d=$(mktemp -d)
python3 -m folio new "$d/reader" --doc harbor-notes --actor reader
python3 -m folio import "$d/reader" examples/replay/mei-delta.json examples/replay/lin-delta.json examples/replay/base-log.json
python3 -m folio text "$d/reader"
```

上例输出“甲梅林”。重复附件幂等；若最后一份附件才发现负载冲突，整个批次被拒绝，原文件保留。库接口为 `replica.receive_many(packets)`。若同一批里仍缺底稿，可运行 inspect 查待补操作。
