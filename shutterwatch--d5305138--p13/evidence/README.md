# 历史恢复版本 1.0.1 的实际证据

当前 **1.1.0 / 规则 2** 的证据见 [V3 证据说明](v3/README.md)。下文全部保留为 **1.0.1 / 规则 1** 的历史记录；回放入口会自动使用冻结旧引擎。

这些文件来自 **2026-12-02 恢复后的执行**。没有把丢失的 1.0.0 日志或摘要冒充新结果。新运行的环境、内容 hash、命令与记录时间见 `run-context.json`；当前最终状态摘要为：

```text
1457900843b1e2de43e6641c360552e241bf5499891a039894b759bb20b0ecc0
```

## 可复核内容

| 文件 | 实际含义 |
|---|---|
| `v0-recovery-initial-failure.txt` | 恢复感知模块前，先执行三项核心探针，真实缺失模块失败 |
| `v0-recovery-passed.txt` | 同一探针补齐实现后 3/3 通过 |
| `unit-tests.txt` | 当前 33/33 语义测试通过，含隐藏信息反事实和报告传递集成 |
| `verification-summary.json` | 教程、被捕、撤退、完整战役以及跨进程重进的机器可读汇总 |
| `verification-run.txt` | `tools/verify_playthroughs.py` 实际 stdout |
| `tutorial-replay.json` | 35 个手写教学动作，91 拍，胜利 |
| `capture-replay.json` | 19 个动作，32 拍，被捕；没有替换为胜利录像 |
| `retreat-replay.json` | 3 个动作，2 拍，撤退；硬币剩 5、不解锁任务 |
| `campaign-replay.json` | 723 个普通动作，8/8 任务完成，16 档案，支持 8 |
| `*-terminal.txt` | 各真实 CLI 的最终终端输出与执行命令 |
| `*-verification.txt` | 独立启动 replay 子命令逐动作核验的输出 |
| `midpoint-terminal.txt` / `resume-terminal.txt` | 第 361 动作后退出第一进程、另起第二进程续玩的输出 |
| `keyboard-check.json` / `key-session.ans` | 真实 POSIX PTY 的断言结果和原始收发后的终端字节；80 列 × 40 行 |
| `terminal-preview.txt` / `.png` | 从 PTY 首个可玩画面提取文本再渲染；排除了画面后单独回显的首个按键 |
| `tactical-preview.txt` / `.png` | 完整真实回放第 73 动作，任务 1 第 83 拍，当前可见守卫与疑心 |
| `render-selection.json` | 预览选择与媒介说明 |
| `author-route-construction.txt` | 当前作者辅助搜索的实际过程；含重物返程中止昂贵搜索后改用合法步行序列的说明 |
| `recovery-production-v1.0.1.json` | 当前冻结生产文件的范围明确清单；不含可变管理文档、证据或自身 |

终端 PNG 是**真实文本的渲染图**，已由作者通过 `view_image` 打开检查。它们不是浏览器截图，也不是桌面截图。原始 PTY 字节保留 ANSI 清屏与真实键盘交互；`--plain` 禁止颜色但不禁止键盘模式重画时清屏。

## 当前逐关结果

| 任务 | 完成拍数 | 带回档案 ID | 累计支持 |
|---:|---:|---|---:|
| 0 | 65 | lesson | 0 |
| 1 | 180 | register, names | 1 |
| 2 | 154 | center, east, carbon | 2 |
| 3 | 210 | minutes, receipt | 3 |
| 4 | 230 | shift, reply, letter | 4 |
| 5 | 228 | film, voice | 5 |
| 6 | 419 | ledger, plates | 6 |
| 7 | 286 | original；另完成两次数据库复制与广播 | 8 |

这里总计 1772 拍。教程单独手写教学路线为 91 拍，完整作者路线的教程段为 65 拍，两者不是同一条路线。第五关先准备货梯，所以能在接应车离开后的第 228 拍成功撤离。所有必要目标连同上述支线使用初始装备数量完成，无购买、无一次性装备消耗。最高支持结局获得实际全程验证；其余两段结局文本已实现，但本轮没有各完整跑一条低支持战役。

全程第 361 个动作之后真实保存，再由另一进程加载并执行剩余动作；最后比较不仅是胜利状态，还包括完整动作列表和最终完整状态摘要。两者全部相同。中间存档、重复回放与临时命令分片放在被忽略的 `.runs/verification/`，不重复进入交付。

## 再现

在项目根目录执行：

```bash
python3 -m unittest discover -v
python3 tools/check_pty.py
python3 tools/verify_playthroughs.py
python3 -m shutterwatch replay evidence/campaign-replay.json
python3 -m shutterwatch replay evidence/campaign-replay.json --frame 73 --plain
```

可选预览生成：

```bash
python3 tools/render_terminal.py evidence/terminal-preview.txt .runs/terminal-preview.png
python3 tools/render_terminal.py evidence/tactical-preview.txt .runs/tactical-preview.png
```

预览工具需要 Pillow 与两个默认系统字体路径，可通过 `--mono` / `--cjk` 指定本机路径。游戏与回放仅依赖 Python 标准库。

作者规划使用隐藏守卫状态，属于**作者验证**。独立评审必须先按 README 盲玩，再使用完整路线查证；本目录不包含独立通过结论。
