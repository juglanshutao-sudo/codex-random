# 目镜漂移标定簿 · Sidereal Crossing

星图上两颗星相距一度，能否装进同一目镜？在关闭跟踪的镜筒上计时，让恒星从视场的一侧穿过中心移到另一侧。本工具把每次时长换算为天球角距离，按镜筒、目镜、配件组合出具真视场直径标定卡，保留原始计时和每次取舍。

## 用一次公开观测复算

earlyriser 在 2019 年 8 月 29 日发表的记录中，用同一台 900 mm 折射镜观测河鼓二（Altair）。26 mm ES62 的穿越用了 424 秒，25 mm Meade HD-60 用了 382 秒。沿用作者采用的近似赤纬 +9°，本工具分别得 **1.750°** 和 **1.576°**。原帖报告 1.75° 和 1.58°；每款只测一次，重复性未知。[原始记录，第 17 帖](https://www.cloudynights.com/forums/topic/664279-26mm-es62-verses-25mm-meade-hd60/)

在本目录运行，需 Python 3.8 或更新版本，仅用标准库，可离线操作。

```sh
python3 crossing.py examples/published.csv
python3 crossing.py examples/published.csv --center-bound-arcmin 5
python3 crossing.py examples/practice.csv --json > my-calibration.json
python3 crossing.py examples/empty.csv
python3 -m unittest -v
```

[公开测量的两张标定卡与偏心情景](evidence/v3/published-scenario.txt) · [带逐次理由和散布的练习报告](evidence/v1/practice-audit.json) · [全部无法采纳的输出](evidence/v1/empty-card.txt)

## 带到望远镜边

1. 每种光路分别记下镜筒、目镜、天顶镜、增倍镜或减焦镜。选择当晚靠近子午线、接近天赤道的亮星，查对应观测日期的赤纬。公开示例保留原作者精度。
2. 先让星走一次，确认沿最宽处横穿。关掉跟踪，把星放到入视边缘外。见到恒星时启动秒表，在另一侧消失时停止。记录完整历时，重新对准，至少再做两遍。
3. 复制 [练习 CSV](examples/practice.csv) 的表头。每一行写一个唯一 id、镜筒 telescope、目镜 eyepiece、配件 accessories、目标 star、十进制度 dec_deg、秒 seconds、决定 decision 和说明 note。南赤纬用负号；无配件写「无」。同一组合保持用词一致。三项光路信息中任一项为空、仅空格，或写「不详」「未知」「未注明」「?」「unknown」时，该行出现在「光路待补」清单，保留计时并等待补录。明确的「无」可以正常归组。[光路混合练习](examples/setup-audit.csv)字段中用半角逗号时用双引号包住该字段。
4. 跟踪开启、镜筒晃动、偏心或云遮的计时标为 exclude 并说明原因，其余由观察者选 keep。保存后把 CSV 路径传给程序。用 `>` 可保存文本卡或 JSON。重算同一文件可按 JSON 中的输入 SHA-256 核对来源。

## 如何读卡

每次宽度（角分）为 `秒数 × (21600 / 86164.0905) × cos(赤纬)`，其中余弦以弧度计算。恒星日取 86,164.0905 秒，一周为 21,600 角分。小视场中心穿越时，以沿等纬圈走过的弧长近似视场直径。先校正每颗星的赤纬，再对同组采纳的角距离等权平均。样本标准差用 n−1 分母，刻画重复性。单条读数单列，全数剔除时保留整张观察记录。

持续偏心会缩短弦长，重复计时和较小的标准差都无法校正。详见 [V0 原始几何试验](evidence/v0/trials.csv)。真实大气折射、观察者反应、赤纬历元、视场边缘形状和安装状态都会影响结果。程序将 |赤纬| ≥ 80° 或单次时角跨度 > 15° 的行置为超出范围。这是本工具的操作边界。小于 5 秒的穿越带提示；非正数、非有限数或缺失字段标为需更正。文件级结构错误（表头、重号、列数）返回退出码 2，请按报错修复后重算。内容级问题保留在正常输出中。

## 偏离中心会差多少

原帖没有估计过中心的精度。若暂设入视和出视中点处，镜筒光轴与恒星的赤纬差绝对值最多为 5′，424 秒那次允许的球面视场直径约为 **104.98151–105.46878′**。将上限设为 0 表示假设精确过中心，此时直径为 104.981584′，常用小角公式高出约 **0.001535 角秒**。这两个量分别描述不同的误差。5′ 是供比较的输入情景，原始 CSV 和原作者的计时保持原样。

运行 `python3 crossing.py examples/practice.csv --center-bound-arcmin 2`，练习组的 4 次采纳计时允许同一个直径落在 **30.13198–30.22266′**。把参数改为 0，各次给出的直径没有交集。实际作业中可按独立估计的过中心能力设上限，看到无交集时复核计时、光路与模型前提。此工具只传播几何偏心界限，计时和赤纬视为已知，所得区间没有置信水平。未指定参数时仅提供中心穿越条件下的小角近似误差。

[模型与区间推导](geometry.md) · [重复观测区间数据](evidence/v3/practice-overlap.json) · [无交集实例](evidence/v3/practice-no-overlap.txt)

## 方法、核查与许可

- Calgary 的步骤 1–16 给出关驱动、校中心、双边计时和三次复测，文中实测表还分列不同光路。这里按其工作次序录入并按实际光路分组。未验证非圆形视场。[RASC Calgary](https://calgary.rasc.ca/telescopes/page4.htm)
- Toronto 的 “Time the drift” 段建议双星十字分划板重复 10 至 12 次。借鉴其记录计时散布的做法；分划板刻度端点和目镜视场边缘是两种测量，本工具只标定后者。[RASC Toronto](https://rascto.ca/content/missing-data-double-stars)
- Hoffelder 描述按目镜直径数视场找星，给出赤道 2 分钟约半度的检查点。这里在 120 秒得到 30.08′，可将输出直径带回该作业。[ASGH](https://asgh.org/articles/member-articles/right-angle-sweep/)
- 实测样本只转录 earlyriser 的数值事实、器材和归属，未复制原帖正文或图片。其观察环境、过中心精度与反应时间未独立测定。练习和 V0 样本均为本项目生成。[观察者原帖](https://www.cloudynights.com/forums/topic/664279-26mm-es62-verses-25mm-meade-hd60/)

[迭代记录](iterations.md) · [V3 测试输出](evidence/v3/tests.txt) · [独立评审](../_lab/batches/20261202-1369b9aa2b/reviews/P07/root-v1.md) · 本项目原创代码、说明和合成练习数据以 [MIT 许可证](LICENSE) 提供。引用资料由原作者保留权利。
