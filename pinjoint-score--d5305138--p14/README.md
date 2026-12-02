# 纸偶动作谱 · Pinjoint Score

**把手与脚的关键帧写成一份可读动作谱，得到保骨长、带角限和接触锁定的纸偶动画。**

这是独立 Python 创作工具。创作者通过 JSON 或 CLI 编辑末端目标、根位移、躯干角度、脚锁、关键帧曲线、角色比例、纸色和舞台构图；工具求解姿态，输出 SVG 序列、PNG、GIF、MP4、contact sheet 和可重开的配方。

**1.1.0 新增可复用局部动作片段与接触感知组合。** 从已有动作摘出双手、步伐或躯干轨道，修改片段，独立重定时和混合，映射到相容角色，再编成一段新表演。三段原始短片与新的 9 秒合成作品都随源码提供。创作入口是 JSON/CLI；项目没有拖动 GUI，也不同于 P04 的速度控制研究。

![四个动作层合成的新表演](outputs/v3/performance/contact-sheet.png)

[观看合成作品 MP4](outputs/v3/performance/animation.mp4) · [GIF](outputs/v3/performance/animation.gif) · [可编辑组合计划](examples/v3/performance.plan.json) · [本轮负责人报告](docs/owner-report-v3.md)

## 快速使用

需要 Python 3.10+。NumPy、SciPy、Pillow 是 Python 依赖；只有 MP4 编码需要系统 `ffmpeg`，其余格式可独立生成。

```bash
python3 -m pip install -r requirements.txt
python3 -m pinjoint init my-score.json --template wave
python3 -m pinjoint inspect my-score.json
python3 -m pinjoint render my-score.json --out my-wave
```

最后一条默认生成 SVG 序列 ZIP、GIF、MP4 和 contact sheet。没有 FFmpeg 时明确选择可用格式：

```bash
python3 -m pinjoint render my-score.json --out my-wave --formats svg,gif,sheet
```

也可以 `python3 -m pip install -e .` 安装 `pinjoint` 命令。以下命令均在本项目目录执行；没有其它项目目录依赖。

## 把已有动作编成新表演

新作品 **A visitor at the paper bridge** 把三段动作素材变成四个独立的层：6 秒步伐压缩到 4 秒，途中叠加 3.5 秒招手，随后用 4.1 秒献礼和附加的根下沉轨道完成轻鞠躬。接收角色的双臂总长从 1.05 改为 1.20，肩部位置也变了；手势按链长归一化迁移，最终仍用接收角色自己的骨长与角限求解。

先从 `step` 摘出步伐，从 `wave` 摘出双手，建立一个自包含组合文件：

```bash
python3 -m pinjoint clip examples/step.json --start 0 --end 6 --tracks root rotation left_leg right_leg --out walk.clip.json
python3 -m pinjoint clip examples/wave.json --start 0 --end 5 --tracks left_arm right_arm --out wave.clip.json
python3 -m pinjoint compose-init examples/v3/visitor-rig.json --duration 9 --title "My paper visitor" --out performance.plan.json
python3 -m pinjoint layer performance.plan.json --name walk --clip walk.clip.json --at 0 --duration 4 --contacts import --hold --out performance.plan.json --force
python3 -m pinjoint layer performance.plan.json --name hello --clip wave.clip.json --at 0.35 --duration 3.5 --weight 0.85 --fade-in 0.3 --fade-out 0.45 --out performance.plan.json --force
python3 -m pinjoint compose performance.plan.json --out performance.json --report composition-report.json
python3 -m pinjoint render performance.json --out my-performance
```

后续修改可以直接对保存的组合操作，不必找到原片段文件。`layer` 按名称更新已有层；`layer-delete` 删除层；`clip-key` 编辑可复用片段的局部时间与归一化值。若想让已经嵌入组合的片段更新，需明确用 `layer --clip` 替换该层的片段，外部文件变化不会偷偷改变已保存作品。

```bash
python3 -m pinjoint layer performance.plan.json --name hello --weight 0.65 --duration 4 --out revised.plan.json
python3 -m pinjoint clip-key wave.clip.json --track right_arm --time 2.5 --value 0.75 0.65 --curve smoother --out edited-wave.clip.json
python3 -m pinjoint layer revised.plan.json --name hello --clip edited-wave.clip.json --out edited.plan.json
python3 -m pinjoint compose edited.plan.json --out edited.json --report edited-report.json
python3 -m pinjoint plan-reopen edited.json --out reopened.plan.json
```

`clip-key` 的手脚值是相对链锚点、以总链长为单位的局部坐标；root 值是相对片段起点、以躯干高度为单位的位移；rotation 值是相对起点的角度。可以用 `--map source_chain=destination_chain` 迁移到不同名称的相容链。映射要求节数相同；这不是任意人体骨架重定向。

### 混合、根位移与脚锁怎样一起工作

| 操作 | 明确语义 |
|---|---|
| `--duration` | 把整段片段线性映射到新的时间长度 |
| `--weight`、fade | 有限的 0–1 权重，乘以平滑淡入/淡出；只混合目标与根/角度轨道 |
| `--mode replace` | 按层顺序混合当前任务目标与该层目标 |
| `--mode additive` | 叠加片段相对第一帧的任务坐标差值 |
| `--hold` | 层结束后保持最后任务值与接触状态，要求 fade-out 为 0；步伐根偏移不会弹回 |
| `--contacts import` | 取得所选链的接触所有权，包含释放区间；任何正权重都导入硬接触，零权重禁用该层 |
| `--contact-policy reject` | 默认拒绝同时要求不同脚点/接触状态的层，写文件前退出 |
| `earlier` / `later` | 明确选择较早/较后层的接触；报告被舍弃的要求、锚点距离与实际求解后果 |

先组合请求根位移与躯干角，再组合归一化末端目标，最后求解刚性 IK。接触激活时用组合后的请求姿态映射一次世界脚点，之后该点固定。骨长与角限优先；`pins-first` 仍可修正根位移以保脚锁，所有修正和残差都保留。组合不会对已求解关节点插值，因为那样会缩短骨头。

组合编译为普通动作谱，包含完整原计划与计划哈希。烘焙网格是 FPS 加上原关键帧/接触/层边界，网格之间线性插值；这是可检查的离散近似。完整机制、坐标公式与取舍见 [V3 设计](docs/v3/design.md)。

### 实测成功与明确失败

正常作品 216 帧的最大骨长误差为 `3.33e-16`，最大脚锁误差 `7.11e-16`，角限误差 0，最大相邻帧关节点位移 `0.1073`，低于本次审计阈值 `0.18`。有效目标全部可达；硬脚锁相对原始混合脚目标仍有最多 `0.5652` 的偏差，这是保留脚点所作的明确取舍。

[接触冲突计划](examples/v3/conflict.plan.json) 默认拒绝导出动作谱。选择 later 后，两个左脚要求相隔 `1.98`，最大根修正 `0.9689`，逐帧最大位移 `1.9849`，并有 125 个未解目标采样；报告 `diagnostics_passed=false`。选择一个接触所有者并不保证运动连续或所有手脚目标都可达。

[超界合成案例](examples/v3/overreach.plan.json) 保留了 `1.3860` 的真实末端残差，骨长和角限仍有效，连续性检查失败。下面是实际 MP4 解码帧，红线连接目标与实际手端：

![合成超界目标的实际视频解码帧](evidence/v3/overreach-decoded.png)

运行 `python3 tools/build_v3.py` 可重演完整提取、编辑、四层合成、保存重开、区间重放、冲突和超界工作流，并重新生成 `outputs/v3/`。新成果与原来的三段 V1 影片分开保存。

## 从一段原创动作继续创作

| 配方 | 时长 / 帧数 | 动作与表达 | 实际输出 |
|---|---:|---|---|
| [wave.json](examples/wave.json) | 5 s / 120 | 两脚固定，抬手、挥动、回落；暖纸与靛蓝部件 | [MP4](outputs/wave/animation.mp4) · [GIF](outputs/wave/animation.gif) · [SVG序列](outputs/wave/svg-frames.zip) |
| [bow.json](examples/bow.json) | 5 s / 120 | 持一片红纸献礼、下沉鞠躬、起身；暮色剪影 | [MP4](outputs/bow/animation.mp4) · [GIF](outputs/bow/animation.gif) · [contact sheet](outputs/bow/contact-sheet.png) |
| [step.json](examples/step.json) | 6 s / 144 | 左脚释放/落地，再右脚释放/落地；蓝纸制图舞台 | [MP4](outputs/step/animation.mp4) · [GIF](outputs/step/animation.gif) · [contact sheet](outputs/step/contact-sheet.png) |

### 1. 改手势与曲线

```bash
python3 -m pinjoint key examples/wave.json --track right_arm --time 2.5 --value 1.0 2.8 --curve smoother --out greeting.json
python3 -m pinjoint key greeting.json --track root --time 2.5 --value -0.05 1.55 --out greeting-lean.json
python3 -m pinjoint key greeting-lean.json --track rotation --time 2.5 --value -5 --out greeting-tilt.json
python3 -m pinjoint key-delete greeting-tilt.json --track right_arm --time 2.5 --out revised.json
```

关键帧的 `curve` 控制它到下一关键帧的区间，可取 `linear`、`smooth`、`smoother`、`hold`。`hold` 有意产生跳变；连续性检查会如实提示，不能靠平滑已求解的关节点掩盖跳变，因为那样会改变骨长。每条轨道必须保留时间 0 的关键帧，最后一帧之后保持最后值。旋转角度按写入的数字连续插值，不自动取最短绕行。

### 2. 编辑接触与角限

```bash
python3 -m pinjoint contact greeting.json --chain left_leg --start 0 --end 5 --point -0.38 0.08 --label "left planted" --out planted.json
python3 -m pinjoint limit planted.json --chain right_arm --joint 1 --range -145 -8 --out limited.json
python3 -m pinjoint inspect limited.json
python3 -m pinjoint contact-delete limited.json --index 0 --out released.json
```

同一链、同一起点的 `contact` 操作替换该区间，其它重叠会被拒绝。`contact-delete` 的索引来自 `inspect`。关节从 0 编号；`limit` 同时把 rest seed 夹入新范围。锁脚点是**明确写入的世界坐标**，不会偷偷在当前动画帧自动取点。区间是 `[start,end)`，全片终点保留恰好到片尾的接触。

### 3. 改角色与舞台

```bash
python3 -m pinjoint rig greeting.json --name "A little courier" --chain right_arm --lengths 0.58 0.52 --width 0.16 --out long-sleeve.json
python3 -m pinjoint stage long-sleeve.json --palette blueprint --backdrop plain --grain 0.15 --bounds -2.8 -0.45 2.8 3.7 --title "A new greeting" --out blue-stage.json
python3 -m pinjoint frame blue-stage.json --time 2.5 --out preview.png
python3 -m pinjoint frame blue-stage.json --time 2.5 --out rig-review.svg --diagnostic
```

可选纸色 `paper`、`shadow`、`blueprint`，背景 `arch`、`sun`、`plain`。JSON 还可设置任意命名链、层次、手/脚/圆形末端、头半径、躯干高度、静态道具或附着于某个末端的道具。改变骨长后目标可能不可达；检查残差再修订动作谱。`rig` 的 `--lengths` 编辑现有链长度；若改变链的节数，应同时在 JSON 中提供匹配的 rest 和 limits。

### 4. 检查并只导出想要的区间

```bash
python3 -m pinjoint check blue-stage.json
python3 -m pinjoint render blue-stage.json --start 1 --end 3 --out selected-take --formats svg,png,gif,mp4,sheet
python3 -m pinjoint audit selected-take
python3 -m pinjoint replay selected-take --out reopened-take
```

时间区间在所选 FPS 的全片采样格上取 `start <= t < end`。即使只导出中段，也会先求解前缀，保留与全片相同的 warm start。`replay` 重新读取输出目录里的配方和设置，校验配方哈希后重导出。要修改导出配方，直接编辑或对 `selected-take/recipe.json` 使用编辑命令，再 `render`；配方被修改后，原 `replay` 的哈希校验会明确拒绝。

编辑命令默认写新文件，已有路径需要 `--force`。导出目录的 `--force` 会验证完整 Pinjoint 导出格式、配方、帧结构、保存参数、每个文件的大小/哈希以及完整目录清单。普通同名 `manifest.json`、空标记、外来文件或目录、修改过的文件、符号链接和越界清单路径都会被拒绝。发布前再次验证；仅替换验证通过且未变化的完整导出。混入自己的说明文件后请选用新输出目录。

## 输出的东西都有什么用

| 文件 | 用途 |
|---|---|
| `recipe.json` | 原始完整可编辑动作谱，可直接重新读取 |
| `manifest.json` | 版本、范围、帧率、帧数、文件 SHA-256 与配方哈希 |
| `poses.json` | 每帧实际关节点、角度、原始目标、有效目标、锁定状态、真实残差、请求与实际根位置 |
| `diagnostics.csv` | 每帧每条链的紧凑诊断；可筛选未到达目标和根位置修正 |
| `audit.json` | 从实际位置重新算的骨长、角限、连接点、接触滑移、目标一致性与帧间最大位移 |
| `svg-frames.zip` / `svg/` | 完整矢量帧；`--loose-svg` 可保留目录形式 |
| `representative.svg` | 默认 ZIP 输出时附带的中间单帧 |
| `png/` | 仅在 `--formats` 包含 `png` 时保留逐帧栅格 |
| `animation.gif` | 使用共享色板；时长按 GIF 的百分之一秒精度分配 |
| `animation.mp4` | H.264 / yuv420p；导出过程会真正全片解码核查 |
| `video-probe.json` | FFprobe 实际读取的编码、尺寸、帧率、帧数与时长 |
| `contact-sheet.png` | 从真实求解帧选出的8帧舞台联络表 |

## 约束和残差的语义

世界坐标 x 向右、y 向上，长度单位由创作者一致使用。躯干旋转与根位置是明确轨道；链锚点在躯干坐标中。每节角度是相对上节的角度，首节相对躯干。

求解器使用已有的 **CCD** 方法：从末端向根更新关节角，立刻夹入范围，再做前向运动学重建。两节链以解析候选作为确定性解/种子，避免完全共线姿态的局部停滞。每帧从上一帧的关节状态选择连续分支。一般多节链仍使用 CCD；没有把这一组合称为新算法。

约束优先次序：

1. 骨长和关节范围始终是硬约束。
2. `pins-first` 联合求锁定链与根平移，以脚锁优先，尽量接近请求根位置。脚锁冲突时保存真实残差并报 `contact_conflict`，不会拉长腿。
3. `root-first` 保留请求根位置，脚锁变为可报告误差的目标；不满足时标记 `pin_slip_root_priority`。
4. 其它末端按目标求解。目标在长度可达区之外时标 `outside_length_reach`；长度允许但有残差时标 `constrained_or_unresolved`。后者不是“已证明不存在任何姿态”。

两脚锁定、肢体角限和大幅根位移可能互相冲突，工具不会保证任意输入都能同时满足。原始手/脚目标与接触覆盖后的有效目标分别保留。`audit_passed` 表示文件声明的几何、残差与连续性检查通过，**不等于每个末端都到达目标**；查看 `unresolved_chain_samples`。三个成品示例的该计数均为 0。故意超界的 [unreachable.json](examples/unreachable.json) 展示真实反馈。

![超界目标的实际诊断渲染](evidence/unreachable-diagnostic.png)

## 已执行的验证与重现

```bash
python3 tests/v0_probe.py
# 这条拒绝的朴素基线应退出1；完整失败输出见 evidence/v0-naive-contact.txt

python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tools/workflow_demo.py
python3 tools/build_examples.py
```

V0 用一个已知的 1+1 两节腿揭示“先平移再吸附脚点”的错误：小腿变成 **1.61245155**。V1 的已知解、不可达目标、角限、三节 CCD、根优先级、矛盾脚锁、区间重放、保存编辑、篡改审计等 13 项测试通过。其工作流脚本实际编辑了新手势与纸色，导出 1–3 秒的48帧，再重开配方；姿态 JSON 和代表 SVG 逐字节一致，原输入保留。

三个短片共 **384 帧**，每帧独立从序列化坐标测量骨长与脚锚误差；三个 MP4 都经 FFmpeg 全片解码，并抽取了真实视频帧供视觉检查。详细数值见 [build-results.json](evidence/build-results.json)、[tests-v1.txt](evidence/tests-v1.txt)、[workflow-v1.json](evidence/workflow-v1.json) 和 [负责人报告](docs/owner-report.md)。PNG/SVG/contact sheet 是程序渲染，抽帧是视频解码结果；没有伪造浏览器截图。独立评审状态见 [reviews](docs/reviews/README.md)。

本轮完整套件 **23 项测试通过**，包含每个数值字段的非有限值/错误类型变异、输出目录保护、已知归一化迁移答案、权重/重定时/hold、接触冲突与组合保存/区间一致性。两个独立 V1 finding 已用原输入实际执行红→绿，作者修正记录见 [V2 corrections](docs/v2-corrections.md)，仍待原评审独立关闭。

新作品 MP4 实际解码为 H.264、1000×720、24 fps、216 帧/9 秒；GIF 为 216 帧/9000 ms。超界 MP4 为 48 帧/2 秒。非对齐区间 `[2.13,5.37)` 的 77 帧与全片筛选完全一致；区间重放姿态与代表 SVG 逐字节一致；计划重开再编译的 score 也逐字节一致。详见 [本轮结果](evidence/v3/results.json)、[CLI 记录](evidence/v3/workflow-commands.json) 与 [测试日志](evidence/v3/tests-final.txt)。原 V1 输出的全部文件哈希保持不变。

## 能力边界、参照和后续

这是二维刚体纸偶编排，不模拟重力、平衡或碰撞；也不提供网格蒙皮、音频、自动走路、图像切片或 Blender/Synfig 文件导入。长片批量渲染和高分辨率 GIF 尚无性能保证。单帧与联络表提供静态审阅，动画播放与暂停交给普通视频/GIF查看器。默认英文画面文字使用系统 DejaVu 字体；自定义中文画面文字应设置 `PINJOINT_FONT` 为覆盖中文的实际字体路径，SVG在外部软件中也需匹配字体。

主要学习的实际工作流：Blender IK 的端点/链/伸展/权重区分；Aristidou 与 Lasenby 的 FABRIK 论文关于刚性长度、不可达目标和迭代约束；Synfig 官方固定关节剪纸绑定教程。阅读范围、原始链接、许可边界、四种视觉方向和取舍见 [design.md](docs/design.md)。文档工作流证明这些操作确实存在，并不构成商业需求调研。

V3 另参考 Blender 官方 NLA 的动作/片段时间、影响权重、混合与保持行为，实际阅读范围和链接保存在 V3 设计中。工具不读取 Blender NLA 文件，也没有声称复刻它的全部语义。

当前版本为 **1.1.0 / implemented_pending_review**。V2 作者修正与 V3 实质实现已完成，两个 Important finding 的关闭及本轮质量结论待独立复验；作者不自签通过。代码与原创几何采用 [MIT License](LICENSE)。
