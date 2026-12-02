# 问题与已有工作评审 · WAL Readmark

评审任务 `/root/research_l`，未参与实现。受审 V1 提交 `af39ec0815d23bf5b276a215a6c16be5614cffe7`。数据 `evidence/default.json` SHA-256 `21549811573ce28f8e94cdbfb0665490cb6d3ee53e579f94f702c7e499a26e43`。环境为 Linux x86_64、CPython 3.12.14、内置 SQLite 3.53.1，临时数据库位于本地 /tmp。

## 文献与可证伪性

核对 SQLite 关于 end mark、PASSIVE 回填不等待和 TRUNCATE 成功返回零的说明，以及 Litestream 持有长期读事务的实现动机。SQLite 的计数代表本代 WAL 已累计到达的帧位置，本实验无从推导磁盘实际写入多少独立页面。三分支对照及逐步可见的值、帧和字节是此项目新采集的材料。预先记录在 `4c24df0` 的 `discovery/lab-p02b.md`，H1/H2/H3 分别有具体失败条件，串行多连接、相同页更新和暂停写入的外推限制适当。[SQLite WAL](https://sqlite.org/wal.html#concurrency) · [SQLite 检查点 API](https://sqlite.org/c3ref/wal_checkpoint_v2.html) · [Litestream](https://litestream.io/how-it-works/)

## 实测

项目 verify.sh 从 /tmp 执行，5 项测试和 V0 对证通过。`python3 -B wal_readmark.py run --repeats 3 --spacing 64 > /tmp/wal64.json` 后的 report 显示 H1 旧先/新先均 3/3、H2 9/9、H3 3/3。改 spacing=7，三轮旧先各得已回填 1→8→15，新先 1→1→15，无读者 15→15→15。三条线在截断前均为 61,832 字节，截断后零。

## L-1：无有效帧的返回值被视为追平

在 SQLite 回滚日志模式的全新文件执行 `PRAGMA wal_checkpoint(PASSIVE)`，实测返回 `(0,-1,-1)`；官方接口给出 -1 哨兵的含义。将重跑 JSON 中第一条 no-reader 的首次 PASSIVE 改为这个真实的返回三元组，保留其他数据，在 V1 运行 report 仍输出 H3 3/3。下面的命令可从项目目录重建问题。

```sh
python3 -B wal_readmark.py run --repeats 1 --spacing 7 > /tmp/readmark-good.json
python3 - <<'PYTEST'
import json
from pathlib import Path
doc = json.loads(Path('/tmp/readmark-good.json').read_text())
trial = next(t for t in doc['trials'] if t['branch'] == 'no-reader')
trial['stages'][0].update(busy=0, log=-1, backfilled=-1)
Path('/tmp/readmark-invalid.json').write_text(json.dumps(doc))
PYTEST
python3 -B wal_readmark.py report /tmp/readmark-invalid.json
```

影响为复算公开 JSON 的读者可能把无法观察 WAL 帧误算为支持 H3；已保存默认采样没有出现该哨兵。建议负责人 /root/p02 要求有效帧数满足 `0 <= backfilled <= log` 再计算证据，对无效观测拒绝或明确标记证据不足，保留原始值。**初判**：默认实验的假设在声明范围内获得支持。报告判据待修后复验。

## V2 独立复验

复验提交 `e155577651928e2fa4b75e58fbb7f35477ec5b7a`，wal_readmark.py SHA-256 `d6fe44fdd9ddd759bca0fbb1042077eb4325bbbb51fd12cdd8e6caa360bf6cf3`。在相同环境重新运行 verify.sh，6 项测试通过。对 V1 留存的原始反例文件执行 report，以状态 2 退出并明确报出所在轮次、no-reader 分支和无效计数 [-1,-1,61832,0]；未输出假设支持数量。

新生成 `run --repeats 3 --spacing 7` 后 H3 为 3/3。另在此新文件中仅将第一轮 no-reader 的首个 PASSIVE 从已回填 15 改为 14，保留有效帧数 15。报告正常计算，H3 降到 2/3，H2 仍为 9/9。修正可区分观测缺失与有效反驳。**复验结论**：L-1 已关闭，问题与已有工作审查通过。三个假设在所述单写者、固定页、串行快照场景内获得支持。

## V3 独立复验

受审提交 `1b8c98f90cb5a2f79d525b7a2c9fbc114e4ceda6`，`evidence/modes.json` SHA-256 `13c193ce179ef1950bc694d4728b1c988a38b45c35ffafd6802155942e35a764`。检查 checkpoint_modes.py 的快照获取、独立数据库、额外 UPDATE 和超时设置，重新运行 `python3 -B checkpoint_modes.py` 与 verify.sh。8 个条件的 16 份观测一致，6 个回归用例通过。没有再写时，持有读事务的 FULL 返回 (0,1,1)，RESTART 和 TRUNCATE 都是 (1,1,1)。再写后，PASSIVE 在仍有一帧积压时返回 (0,2,1)，其他三种都返回 (1,2,1)。读者退出后仅 TRUNCATE 当即把长度降至零。

另作时序反例：在新 WAL 中更新一行，先做 FULL 得 (0,1,1)，再让第二连接 BEGIN 并读取该行；保持读事务，首连接 TRUNCATE 便成功返回 (0,0,0)，WAL 为零字节，第二连接仍读到相同数值 2。结论依赖读者取得快照时是否仍需借助 WAL，和官方检查点定义吻合。**V3 结论**：新增八条件实验在声明范围内获得支持，L 通过。[SQLite 检查点模式](https://sqlite.org/c3ref/wal_checkpoint_v2.html)
