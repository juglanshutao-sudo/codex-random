# P13 · V1 独立系统评审

2026-12-03，评审人 `/root/system_audit`，未参与本作研发。来源为批次 `20261202-bd335369`，冻结提交 `ce00677463e52d3c1cd151089ddd8ec93186ecd5`。在仓库根目录通过下列命令建立隔离目录，以下实测均在其中使用 Linux 和 CPython 3.12.14。

```sh
review_dir=$(mktemp -d)
git archive ce00677463e52d3c1cd151089ddd8ec93186ecd5:inherited-rank--bd335369--p13 | tar -x -C "$review_dir"
cd "$review_dir"
```

## 结论

经典反转、传递捐赠、剩余捐赠及交接次序通过。独立核验入口可以给含非法指令的记录签发成功结果。保存路径与输入文件相同会改写用户脚本。两个问题均应在产品修订后复验。

## 实际检查

- 执行 `python3 -B v0.py`、`python3 -B verify.py` 和 `python3 -B oracle.py evidence/*.replay.json`。五份记录均通过。原测试对 160 份输入生成 320 个调度，复核了 9,540 帧。
- 逐项对照公开 Pintos 用例。持有 A、B 的线程在释放 A 后仍应保持来自 B 的高优先级。项目将锁操作映射为零拍，并在每次交接后更新等待边。嵌套课例第 2 拍 H→M→L，两级实际优先级均为 9；第 4 拍交接 A 后 L 恢复为 1。[Pintos priority-donate-multiple2.c](https://raw.githubusercontent.com/wookayin/pintos/master/src/tests/threads/priority-donate-multiple2.c)
- 另造相同优先级的两名等待者。记每项为“到达拍、基础优先级、脚本”：L 为 0、1、锁 R/算 2/解 R；J 和 H 均为 1、8、锁 R/算 1/解 R，输入中 J 在 H 之前；X 为 3、10、算 1。实跑 `python3 rank.py compare custom.json --save custom.r`、`python3 rank.py inspect custom.r 2`、`python3 rank.py replay custom.r` 和 `python3 oracle.py custom.r`。H 和 J 的阻塞区间分别为 [1,2)、[1,4)。第 2 拍先移交给 H 并保留 J 的等候边，第 4 拍再移交给 J。两种策略各 18 帧通过。

## 核验器误收非法记录

以下命令先生成真实的无权解锁错误记录，再只改其中的指令名。

```sh
cat > unowned.json <<'JSON'
{"title":"unowned","jobs":[{"id":"A","arrival":0,"priority":1,"script":[["unlock","R"]]}]}
JSON
python3 rank.py compare unowned.json --save unowned.r
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('unowned.r').read_text())
r['script']['jobs'][0]['script'][0][0] = 'dance'
Path('bad.r').write_text(json.dumps(r))
PY
python3 oracle.py bad.r
python3 rank.py replay bad.r
```

`oracle.py` 退出 0 并报告两种策略各两帧通过；`rank.py replay` 退出 1 并给出非法指令。核验器的 `audit` 对未匹配的非 lock 操作一律推断为无权解锁，且入口未验证脚本语言。复验时，无效操作必须从两个入口均被拒绝，真正的 `unlock-unowned` 应仍能通过回放与独立事件核验。

## 保存命令覆盖输入

在隔离副本执行 `cp examples/classic.json copy.json`，随后执行 `python3 rank.py compare copy.json --save copy.json`。退出 0，原文件被换成带 `format/off/on/script` 的记录。再次执行 `python3 rank.py compare copy.json` 得到 `expected title and jobs`。直接用写入模式打开目标会改写当前场景。复验同一文件及其别名时应返回明确诊断，前后内容摘要应相等；另存到一个新文件后仍能正常重放。
