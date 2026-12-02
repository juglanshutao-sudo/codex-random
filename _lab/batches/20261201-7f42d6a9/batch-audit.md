# 批次 20261201-7f42d6a9 交付入口抽查

2026-12-02，批次抽查角色 `/root/batchaudit`。从 Git 索引列出的文件制作独立目录副本，在该副本实际运行 16 项。16 项均得到 README 说明的结果。P06 的示例刻意含缺档和歧义，生成报告后按约定退出 1。P09、P10、P12 另在 Chromium 中经本机 HTTP 服务打开，三个页面均成功载入，无 JavaScript 页面异常。

## 逐项命令与观察

从对应项目目录执行表中命令。先按项目 README 安装依赖，并为会写文件的命令使用新输出路径。本次使用 Linux、CPython 3.12.14、Node、Chromium、Fontconfig 与 FFmpeg。

| 槽位与操作说明 | 本次执行的入口 | 实际观察 |
|---|---|---|
| [P01 光子停表](../../../photon-stop--7f42--p01/README.md) | `python photon.py demo --family line --photons 0.5 --true-sigma 1.5 --factor 1.2 --seed 20 --partition holdout --out out/line` | 1,176 次光子计数分为拟合 947、留出 229；选择第 64 轮，真值最优为第 3 轮。生成重建图、曲线、数值数组和选择记录。 |
| [P02 车流记忆](../../../jam-memory--7f42--p02/README.md) | `python verify.py` | C 核心与 Python 标量参考逐帧对照；56 个无随机刹车环达到解析稳态，40 条成对轨迹通过 2,800 次栅格和守恒检查。 |
| [P03 八度轨](../../../octave-rails--7f42--p03/README.md) | `python octave.py case --low 220 --b-low .0002 --b-upper .0004 --decay .65 --pairs pairs.csv` | 三种调法的上音为 440.0000、440.1320、441.4077 Hz，留出 RMS 为 7.8485、7.4572、4.3308 Hz，同时导出分音表。 |
| [P04 纹理偏角](../../../grain-direction--7f42--p04/README.md) | `python grain.py render --out audit-picture --budget 16 --angle 18 --frequency 0.71` | 导出真值及四种采样结果的五份 NPY、参数 JSON 和 PNG 对照图。 |
| [P05 声场交班单](../../../take-roll--7f42--p05/README.md) | `python take_roll.py "examples/day/Unit A" roll-A` | 新建交接目录，报告 1 份素材通过，0 份待复核，0 个错误。 |
| [P06 曝光包围清单](../../../bracket-manifest--7f42--p06/README.md) | `python bracket_manifest.py examples/captures --pattern=-2,0,2 -o manifest.json` | 扫描 15 帧，输出 2 组完整包围曝光，另有 9 帧待复核，退出码为 1。 |
| [P07 断迹簿](../../../trace-breaks--7f42--p07/README.md) | 下方四步 GPX 往返命令 | 初扫 2 条轨迹、4 段、9 点，列出 4 条候选边。切断指定两边后能重新扫描导出，保留边仍可查。 |
| [P08 经纬提综单](../../../loom-lift--7f42--p08/README.md) | `python loom_lift.py examples/point-sampler.wif --out my-sampler --mode repeat --limit 2`，再运行 `python loom_lift.py examples/point-sampler.wif --trace 1 12` | 12 个经端、21 梭，两种提综计算一致。第 1 梭第 12 经端可查回穿综、提综、踏盘和系结原行。 |
| [P09 静水泊地](../../../stillwater-moorings--7f42--p09/README.md) | `node tools/verify.cjs`，并在浏览器打开本地服务首页 | 六图遍历通过。首图 Gull Post 最短路线为连续向东五步。浏览器载入游戏，页面含 13 个按钮。 |
| [P10 开口字样](../../../meter-type--7f42--p10/README.md) | `python tests/install.py`、`fc-scan --format='%{family}' fonts/MeterType-Variable.ttf`，并打开本地字样册 | 临时 Fontconfig 安装能按族名找到发布字体，FreeType 读到 Meter Type/Gauge 和取值 0–100、默认 45 的 Aperture 轴，浏览器加载字样页。 |
| [P11 楼有一张嘴](../../../carrier-letters--7f42--p11/README.md) | `python verify.py --release release` | 校验发布文件，解码 1,127,850 帧、46.99375 秒、3 幕，主字幕 18 段，对照字幕 9 段。 |
| [P12 第九只信封](../../../ninth-envelope--7f42--p12/README.md) | `node tools/verify.cjs`，并在浏览器打开本地服务首页 | 穷举 81 条投递路线。四类合法归档出现次数分别为 9、81、9、9。浏览器载入信柜首页，显示 6 个按钮。 |
| [P13 迁移见证](../../../suite-shift--7f42--p13/README.md) | `python suite_shift.py compare examples/real/bookworm.Packages examples/real/trixie.Packages liblzma-dev --batch liblzma5 -o suite-report.json` | 报告将仅迁移 liblzma5 定位为极小失败集，并列出原开发包的精确等版依赖与不匹配的新版本。 |
| [P14 实根证书](../../../root-box--7f42--p14/README.md) | `python propose.py examples/published.json published.proof.json`，再运行 `python replay.py examples/published.json published.proof.json` | 生成与独立重放均给出 4 个已证、互不相交的根箱，未判定列表为空。 |
| [P15 整数饰带图册](../../../frieze-atlas--7f42--p15/README.md) | `python atlas.py solve examples/hexagon.json -o my-atlas.json`，再运行 `python atlas.py verify my-atlas.json` 和 `python atlas.py show my-atlas.json` | 6 个标签、3 步剥耳、30 个周期菱形行列式通过，终端可打印完整阵列与证明。 |
| [P16 证明切片](../../../proof-slice--7f42--p16/README.md) | `python proofslice.py audit examples/two-shifts.vipr`、`python proofslice.py slice examples/two-shifts.vipr combined -o combined.vipr`、`python proofslice.py audit combined.vipr` | 输入 8 条推导；导出后重读通过，保留 5 条推导及下界 1。 |

P07 的往返检查使用一个新的项目副本，在该目录执行。

```sh
python trace_breaks.py scan samples/field-log.gpx --seconds 300 --meters 500 -o scan.json
python trace_breaks.py review scan.json --cut T1.S1.P4 T1.S1.P6 --keep-rest -o decisions.json
python trace_breaks.py apply samples/field-log.gpx decisions.json -o split.gpx
python trace_breaks.py scan split.gpx -o check.json
```

三个静态界面均通过本机 HTTP 服务的项目首页访问，Chromium 等待页面标题出现和字体加载完毕。复现时可分别在 P09、P10 或 P12 目录执行以下命令，打开 `http://127.0.0.1:8000/`。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

## 文件、相对链接与许可

- 在汇总表已包含 16 项时扫描本批项目及批次文档。计入已纳入索引的 Markdown、HTML 文件，共处理 368 处本地文档、图像、脚本或目录引用；目标均有 Git 索引条目或属于索引中的目录。统计针对归档本报告之前的快照。
- 抽查 Git 索引与提交文件名。未见 Python 字节码、临时渲染目录、依赖目录或私钥进入候选发布文件。P11 交付物中的 PEM 为公开验签密钥。P08 工作树当时留有不在索引中的 Python 缓存。
- P01 已明确项目未另行授予独立开源许可证，第三方依赖适用各自条款。P10 元数据和 README 已统一为在本机 8000 端口启动字样册。
- P07 的外部 GPX 样本附固定上游版本、SHA-256、许可证和 NOTICE；P13 的 Debian 摘录附镜像、完整输入哈希与离线复现说明。P10 将原创字体的 OFL 与程序、版面的 CC0 分列。核查范围为随包材料和声明。

## 抽查边界

本次按预装的声明依赖执行。没有从空环境重新安装全部第三方工具，没有再次运行四项研究的全部参数扫描，也未重做外部求解器、物理设备、人耳感知或长时间全流程测评。相对链接核查覆盖仓库内目标；外部服务可用性与远端交付提交由批次维护者另行核对。各项专项修复和独立复验记录见[批次交付表](report.md)。
