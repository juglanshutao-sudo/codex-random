# 单开关排练簿 · Switch Rehearsal

在同一张沟通板上，把一组带时间戳的按压用两套设置各重放一次。第一下锁定哪一行？第二下提交了哪个词？适合使用辅助与替代沟通（AAC）的人与沟通伙伴一起复盘。工具离线运行，定位是教学和日志解释。临床诊断、辅助设备处方和个人扫描速度建议超出用途。

## 先试一次

Python 3.10 或以上，无第三方依赖。在本目录运行：

```sh
python3 replay.py examples/pause.obf examples/log.json examples/600.json examples/850.json
python3 replay.py examples/pause.obf examples/log.json examples/600.json examples/850.json --json > report.json
python3 replay.py examples/pause.obf examples/log.json examples/600.json examples/manual.json
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

示例是一张原创单页中文文字沟通板，保存为 Open Board Format 0.1，提供五个可说的按钮及一个刻意留空的格子。日志为手写演示。第一条试次的按压在 600、620、1200 ms。600 ms 步长在 600 ms 刚好进入第二行，620 ms 被消抖，到 1200 ms 进入该行第二格“帮我”。850 ms 步长下同一组按压会选中第一行的“再来一次”。另一条试次在两个设置下均选中“再来一次”。[完整输出](evidence/v1-summary.txt) · [逐窗口 JSON](evidence/v1-report.json)

## 导入自己的单页与试次

直接使用单个 UTF-8 JSON 格式的 .obf；程序读取 id、buttons、grid.rows、grid.columns 和 grid.order。坐标从 1 开始。按钮可使用字符串或整数 ID，内部按字符串对齐，数字 1 与字符串 "1" 不得声明为两个不同按钮。名称取 label、vocalization、ID 中的第一个非空值。隐藏按钮作空格处理。图片、声音及跨页链接均不加载。导航、动作、声音索引等字段用于标记词输出不可从位置确定。

复制 examples/log.json，填写来源 source、与板相同的 board_id 和 trials。每条独立试次从已知的 0 ms 起算，用唯一 id、观测终点 end_ms 以及非递减的按下沿 presses_ms 表示。输入应在设备记录的起扫时刻或手动等待的起点切段。每条最多一次选择；跨词连续日志要先按真实边界切段。可选 target 表示当时有记录的目标按钮。可选 observed 表示日志记下的实际词输出对应的按钮 ID，明确的 null 表示记录到没有词输出，省略表示不知道输出。示例同时演示三种标记。只需相对时刻和匿名试次号。

两份配置名称应不同。时间用整数毫秒；period_ms 是一般步长，first_extra_ms 是进入行或格阶段首窗口的额外停留，绕回第一项时按一般步长。debounce_ms 从上一次被接受的按压起算，相等时可接受，抖动不会推迟下一次可接受时刻。cycles 为行、格各自允许的完整轮数。initiation 取 auto（0 ms 高亮第一行）或 press（第一下仅启动）。blanks 取 skip 或 include；两者都跳过整行为空的行。include 会扫过有词行里的空格，选中记 blank。

时钟先于同刻按压，窗口按左闭右开解释。锁行、启动或提交在按下的瞬间发生；新阶段从该时刻计时。最后一轮结束时立即 timeout；按压位于截止点或终止后均记 after_terminal。日志终点上仍处理按压；未提交且未超时则记 unfinished。trace 的 from_ms、to_ms 标记相邻状态之间的时刻，边界上的转换可产生零长记录。无真实设备时钟或扫描相位的日志无法唯一恢复高亮。

## 读报告

logged_inputs 保存输入来源、按压、可选目标和可选的已知提交；simulated_runs 保存配置、逐次高亮窗口、实际物理行列索引和模拟提交。两份运行都是固定输入下的计算。即使一种配置与设备设置相同，状态、反应时间与使用体验仍需在该设备上核实。命中与选择数量以物理格为单位。matches_logged_output 在简化的普通词格模型中比较按钮 ID 与 observed，未知为 null。带 load_board、action、actions、sound_id 的按钮仍可按位置命中，modeled_output.status 为 unmodeled，即使 observed 明确为 null 或某个 ID，比较仍为 null。模型不预测设备具体语音；button_models 分开保存显示 label 与板内 vocalization。hit 与 wrong 对有目标且选中非空按钮的试次判分；无目标的提交记 unscored，空格单列。

paired_differences 按试次列出选择位置/按钮与结果类别是否变化。两边都提交时给出从试次开始至提交的耗时差（第二配置减第一配置）。时间汇总只包含已选格试次（包括选中空格），分母会随超时变化。本工具不采集真实使用者按压，不预测调整速度后的反应，只在固定单页上重放。与真实设备有关的选后延迟、格扫描超时后返回行扫描、多级分组、音频线索、长按和松开事件尚未建模。

## 需求依据与借鉴

| 已观察的来源 | 借鉴的能力 | 范围差距与本项目的推断 |
|---|---|---|
| 一项 Scanning Wizard 评估让十名开关扫描使用者及十名专业人员参加初访，五名使用者完成多周流程。论文列出启动模式、扫描速度等商业系统选项。[Koester 与 Simpson](https://pmc.ncbi.nlm.nih.gov/articles/PMC5967995/) | 显式记录每套配置，并区分锁行、选词两步 | 推断沟通伙伴可能需要核对某个词为何被选中。本项目未评估个体表现，也没有采集需求访谈。|
| RESNA 的研究讨论行列高亮、自动启动、使用者按压时间与扫描速率之间的关系。[Simpson 等](https://resna.org/sites/default/files/legacy/conference/proceedings/2006/Research/CAC/Simpson.html) | 用毫秒级窗口回看同一按压是否刚好跨界 | 此处用固定按压做条件对照，没有使用经验公式给个人推荐速度。|
| OpenAAC 提供单页 OBF 与板组 OBZ 格式，用于 AAC 软件间的沟通板交换。[格式文档](https://www.openboardformat.org/docs) · [项目](https://github.com/open-aac/openboardformat) | 直接读真实 OBF 的按钮 ID、网格次序和占位，保留物理坐标 | 本工具使用单页读入子集及自定义试次 JSON，尚无特定 AAC 设备的导出适配。|

## 版本记录

V0 先在独立小脚本中固定双行手算与超时条件。[预期](evidence/v0.md) · [原始结果](evidence/v0.txt) · [复跑脚本](evidence/probe_v0.py)

V1 实现完整的行列、手动启动、消抖、首步延长、空格、限轮、观察终点、双配置对照与日志导出。九项测试含 2,010 个时刻组合的独立整数商核对。[测试记录](evidence/v1-tests.txt) · [源文件](replay.py)


V2 按独立评审将物理选格与词输出模型分开。报告 schema 2 保留普通词格的 ID 比较，对动作、导航和媒体按钮报告未知。用真实导航页、命令板与带 vocalization 的普通词格复验。[初审](docs/reviews/practical-v1.md) · [真实样板来源](examples/upstream/README.md) · [复验输出](evidence/v2-check.txt)

```sh
python3 replay.py examples/upstream/actions-projection.obf examples/upstream/actions-log.json examples/upstream/100.json examples/upstream/120.json
python3 replay.py examples/upstream/links-root.obf examples/upstream/links-log.json examples/upstream/100.json examples/upstream/120.json --json
```

## 按压时间若有记录误差

```sh
python3 replay.py examples/pause.obf examples/log.json examples/600.json examples/850.json --timing edge 25
python3 replay.py examples/pause.obf examples/log.json examples/600.json examples/850.json --timing edge 25 --json > sensitivity.json
```

V3 可指定试次与误差半径（1–100 ms）。在 edge 试次中，单独把第一下改为 599 ms，600 ms 配置选中“喝水”；改为 601 ms 则选中“停一下”。第二下移动至任一合法替代时刻，选格都保持原样。相同 ±25 ms 下，850 ms 配置的三次按压都没有单次移动改变选格。这个观察只描述固定板与日志下的时序敏感性。日志时钟精度由使用者自行提供。

结果逐下列出实际检查的替代时刻数、选格改变数和两侧最近变化。JSON 的 timing_sensitivity 含每个见证的完整 presses_ms，可替换到该试次后用原命令复跑。分母会因相邻按压和试次边界裁剪；0/0 表示没有合法的替代时刻。模型逐个移动时间戳，未覆盖多个时刻同时漂移。命令按钮在该分析中仍只按物理位置比较。[V3 方法](evidence/v3-method.md) · [实跑结果](evidence/v3-summary.txt) · [可重放见证](evidence/v3-report.json) · [测试](evidence/v3-tests.txt)

V2 修复阶段的源码、测试及样例可独立解包并运行。校验及复跑：

```sh
sha256sum -c evidence/v2-source.sha256
stage=$(mktemp -d)
tar -xzf evidence/v2-source.tar.gz -C "$stage"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v)
```
