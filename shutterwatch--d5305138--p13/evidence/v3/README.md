# 当前证据：1.1.0 / 规则 2 / 实质 V3

这是 2026-12-02 当前工作树的真实执行记录。作者 `/root/p13`，原项目/原批次不变。历史 1.0.1 证据保留在上一级，不能把两版摘要、动作数或测试数混用。运行环境和命令见 [run-context.json](run-context.json)，当前机器可读结果见 [verification-summary.json](verification-summary.json)。独立评审仍待原评审复验；这里都是作者验证。

## 当前最终结果

| 流程 | 普通动作 | 拍数 | 结果 |
|---|---:|---:|---|
| 手写教程 | 35 | 91 | won |
| 原被捕负例 | 19 | 32 | captured |
| 原撤退负例 | 3 | 2 | retreated，消耗 1 硬币 |
| 完整战役 | 721 | 1772 合计 | 8/8 关、16 档案、支持 8、额度 28、装备无消耗 |
| 协作捕获 | 59 | 177 | B 找到留在原地的玩家 |
| 协作脱离 | 70 | 215 | 脱离调查并 retreat，非关卡胜利 |
| 接应车超时 | 7 | 180 | failed |

完整战役 digest 为 `aacfaf02e53e1e939d37ed72f50d0b435d32e2f7aad65a68063124eaf6b1789f`。逐关拍数为 65、180、154、210、230、228、419、286。第 360 动作换进程保存重进，所有 actions 与最终 digest 相同。另在协作 t157 的在途报告、t159 的已分配岗位分别换进程，结果一致。

`unit-tests.txt` 是本轮 52/52 测试输出。新增小模型由作者单独编写，不导入生产 AI、声音、导航作为答案；用手算走廊时间线和 Bellman–Ford 的 80 张声场作比较。它不是独立评审员出具的结论。

## 可复核文件

| 文件 | 实际含义 |
|---|---|
| `*-replay.json` | 上述七个真实 CLI 流程的动作、完整状态 digest 与可见地图 |
| `*-terminal.txt` / `*-verification.txt` | 执行 argv、真实终端输出、另启 replay 进程的结果 |
| `midpoint-terminal.txt` / `resume-terminal.txt` | 完整战役中点跨进程恢复 |
| `case-157-*-terminal.txt` / `case-159-*-terminal.txt` | 在途报告与外围任务跨进程恢复 |
| `verification-run.txt` / `verification-summary.json` | 当前最终汇总，非旧版数字的复制 |
| `cooperation-timeline.json` | 先核验真实回放，再提取的作者诊断时间线；含隐藏状态，不是正常游戏情报 |
| `keyboard-check.json` / `keyboard-run.txt` | 真实 80×40 POSIX PTY 四组流程及退出码 |
| `key-session.ans` / `key-reopen.ans` | WASD、箭头、步态、E 关灯、保存、帮助、Q、新进程重开原始字节 |
| `key-cooperation.ans` | t163 守门、intel、t165 改岗、导出、保存退出原始字节 |
| `key-replay.ans` | 真实回放左右箭头、回到同一动作、Q 原始字节 |
| `key-case-preparation.txt` | 为协作 PTY 创建存档时执行的普通 CLI 前缀，未注入状态 |
| `terminal-preview.txt/.png` | 真 PTY 的初始教程屏幕 |
| `lamp-fixed-preview.txt/.png` | E 关灯后“灯已熄灭”的课程；P13-CR-OBS-001 的作者修复证据 |
| `cooperation-preview.txt/.png` | t163 实际 B 在 `(20,6)` 外围观察，与 A 的落点搜索分开 |
| `aged-preview.txt/.png` | t165 B 改岗并移动，玩家听到旧线索的新外围声明 |
| `legacy-source-manifest.json` | 改动前逐字节冻结的旧引擎九文件 |
| `legacy-baseline-verification.txt` | 冻结旧入口实际重放原 723 动作 |
| `legacy-dispatch-verification.txt` | 新 replay 入口派到规则 1 后仍精确验证原 digest |
| `production-v1.1.0.json` | 有排除规则的生产范围清单，不是根代理 canonical Git manifest |

四张 PNG 均是**真实应用已输出文字的渲染**，作者已经实际打开检查。它们不是浏览器、桌面或终端模拟器截图。中文、坐标、课程、模式与年龄信息在 80 列画面中可读。原始 `.ans` 保留 ANSI 清屏；`--plain` 只禁用颜色。

## 保留的真实失败与中间记录

| 文件 | 属于哪个阶段 |
|---|---|
| `red-cooperation-and-hint.txt` | 实施前 4 测试、5 失败；灯灭/遮灯提示及角色/岗位/期限未实现 |
| `green-initial-cooperation.txt` | 最初角色与灯提示实现后的有限绿色检查 |
| `tests-first-integration.txt` | 初期 37 项通过；不是最终 52 项 |
| `cooperation-expanded-initial.txt` | 窄口选点失败及声学测试夹具污染共享地图错误 |
| `cooperation-expanded-green.txt` | 修正上述问题后 16 项协作检查通过 |
| `red-observation-facing.txt` | 真实协作捕获的日志将目击朝向误报成移动后朝向 |
| `pty-initial-failure.txt` / `key-cooperation-initial.ans` | 首轮 PTY 的 intel 缺绝对失效拍；之后补齐并重跑 |
| `first-v1-route-on-v3.txt` | 中间巡逻方案下旧路线被拦、随后脚本停止；不是最终冻结回放 |
| `pre-log-correction-verification-run.txt` | 目击朝向修正前的一次整套作者运行；捕获摘要已被最终版本替代 |

中间失败记录没有被删去，也不被当作当前通过证据。测试夹具错误单独说明，不伪称产品缺陷。

## 再现与版本选择

```bash
python3 -m unittest discover -v
python3 tools/verify_playthroughs.py
python3 tools/check_pty.py
python3 tools/trace_cooperation.py
python3 -m shutterwatch replay evidence/v3/campaign-replay.json
python3 -m shutterwatch replay evidence/v3/cooperation-capture-replay.json --frame 45 --plain
# 原版文件自动派到冻结规则 1 引擎
python3 -m shutterwatch replay evidence/campaign-replay.json
# 继续旧存档时明确用旧游戏
python3 -m shutterwatch.legacy_v1 --save /path/to/campaign.json
```

verify_playthroughs 的重复存档、保存备份、分片和续玩副本在忽略的 `.runs/v3/verification/`；PTY 中间存档在 `.runs/v3/pty/`。交付只保留必要的真实回放、原始终端字节和结果，不把临时缓存列入生产源码。
