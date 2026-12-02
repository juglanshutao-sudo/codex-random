# P10 r7 候选验证

原单 `33f78d6c-p10-deepen r1`，本次范围由 `dot-v4-70-33f78d6c / r7` 指定。原验收提交为 `dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2`。读回的 `main@0904a8a1f1e1209d7e20f055bf627da239355e48` 与它的 P10 目录树相同，均为 `cc03f638bd12119cfc29b9d15b5bec99b88375a3`。以下为执行方在 Linux 和 Chromium 156.0.8078.79 的实测，供 Dot 独立验收。[r7 清单](https://github.com/juglanshutao-sudo/codex-random/blob/3288b3e9f607c0be286cbc36d3826360fb62edd0/orchestration/dot-v4-full-20261203/salvage-next-r7.json) · [原单回执](https://github.com/juglanshutao-sudo/codex-random/blob/685853858a599da555df8686ddceab8448181e44/orchestration/dot-v4-full-20261203/batch-33f78d6c/p10-development-accepted-r1.json)

原版在 206 × 134 棋盘格上分批搭桥。原会话保存的五份下载共有同一原稿及有序桥列表的不同前缀。仓库保存了[3,399 桥下载的无损压缩副本](../../checks/fixtures/v3-checker.bridgecut.json.gz)。检查程序先重建五个文件，与原下载分别核对 SHA-256，再交给真实浏览器。

| 桥数 | 原版从下载文件重开 | 候选重开后剩余孤岛 |
|---:|---|---:|
| 2,944 | 成功 | 1,695 |
| 3,000 | 成功 | 1,472 |
| 3,001 | 拒绝 | 1,468 |
| 3,008 | 拒绝 | 1,440 |
| 3,399 | 拒绝 | 0 |

从 2,944 桥起，点击批量接桥得到 3,008 桥。原版将其写入自动草稿，刷新后却打开默认的夜航蛾。候选在刷新后恢复相同的设计名、原稿行、桥的顺序、端点及宽度。继续批量搭桥得到与旧成品相同的 3,399 桥工程，导出 SVG 的 SHA-256 为 `afcb38a5ef885f63b87ca4050ed37a9000cec252cbc6343e0cd281fb8cfa2fcb`，与原版成功导出的 SVG 逐字节一致。3,002 → 3,001 的撤销及随后重做均成功。把末座桥的端点移出画板或将宽度改为 6.5 mm 时，打开操作会拒绝该文件，并保留原有设计。[基线结果](baseline.json) · [候选结果](candidate.json) · [解压离线包重放](offline.json)

边界测试在同一图稿中加入不会改变切口的短桥，构造正好 3,000,000 字节的工程。这个输入用于检查序列化上限。浏览器能重新保存完全相同的文件。在上限处，单桥、手工桥、批量搭桥和增宽被拒；历史仍可撤销或重做。打开 3,000,001 字节的外部文件保留当前工作。浏览器中已有的超限旧草稿可原样下载；取消替换保留原件，确认后才写入当前工程。另用存储接口抛出配额错误，验证先前的 3,001 桥草稿保留，当前 3,002 桥仍可下载。[上限与恢复实测](limits.json)

在项目目录运行下列命令。需要 Python、Playwright 以及 Chromium，可用环境变量 `CHROMIUM` 指定浏览器。脚本使用临时浏览器配置及本机回环地址。

```sh
python -B checks/dense_saves.py
python -B checks/save_limits.py
```

将旧提交的本项目导出到独立目录后，可用当前检查脚本的 `--site 旧项目路径 --baseline` 重放旧行为。将 `offline.zip` 解压并传入 `--site 解压目录` 可检查实际下载包。浏览器本地配额随环境变化。数字切割文件的核对范围为几何与原 SVG 一致性，实体强度沿用 V3 的试切说明。
