# 纸偶动作谱 · Pinjoint Score

**把手与脚的关键帧写成一份可读动作谱，得到保骨长、带角限和接触锁定的纸偶动画。**

这是独立 Python 创作工具。创作者通过 JSON 或 CLI 编辑末端目标、根位移、躯干角度、脚锁、关键帧曲线、角色比例、纸色和舞台构图；工具求解姿态，输出 SVG 序列、PNG、GIF、MP4、contact sheet 和可重开的配方。三段原创短片随源码提供。没有拖动 GUI，也不把控制研究里的速度轨迹当作动画编辑流程。

![原创问候动作的contact sheet](outputs/wave/contact-sheet.png)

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

编辑命令默认写新文件，已有路径需要 `--force`。导出覆盖只接受含 Pinjoint `manifest.json` 的既有导出目录，编码成功后才替换旧目录；不会把任意用户目录清掉。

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

V0 用一个已知的 1+1 两节腿揭示“先平移再吸附脚点”的错误：小腿变成 **1.61245155**。生产求解器的已知解、不可达目标、角限、三节 CCD、根优先级、矛盾脚锁、区间重放、保存编辑、篡改审计等共 **13 项测试通过**。工作流脚本实际编辑了新手势与纸色，导出 1–3 秒的48帧，再重开配方；姿态 JSON 和代表 SVG 逐字节一致，原输入保留。

三个短片共 **384 帧**，每帧独立从序列化坐标测量骨长与脚锚误差；三个 MP4 都经 FFmpeg 全片解码，并抽取了真实视频帧供视觉检查。详细数值见 [build-results.json](evidence/build-results.json)、[tests-v1.txt](evidence/tests-v1.txt)、[workflow-v1.json](evidence/workflow-v1.json) 和 [负责人报告](docs/owner-report.md)。PNG/SVG/contact sheet 是程序渲染，抽帧是视频解码结果；没有伪造浏览器截图。独立评审状态见 [reviews](docs/reviews/README.md)。

## 能力边界、参照和后续

这是二维刚体纸偶编排，不模拟重力、平衡或碰撞；也不提供网格蒙皮、音频、自动走路、图像切片或 Blender/Synfig 文件导入。长片批量渲染和高分辨率 GIF 尚无性能保证。单帧与联络表提供静态审阅，动画播放与暂停交给普通视频/GIF查看器。默认英文画面文字使用系统 DejaVu 字体；自定义中文画面文字应设置 `PINJOINT_FONT` 为覆盖中文的实际字体路径，SVG在外部软件中也需匹配字体。

主要学习的实际工作流：Blender IK 的端点/链/伸展/权重区分；Aristidou 与 Lasenby 的 FABRIK 论文关于刚性长度、不可达目标和迭代约束；Synfig 官方固定关节剪纸绑定教程。阅读范围、原始链接、许可边界、四种视觉方向和取舍见 [design.md](docs/design.md)。文档工作流证明这些操作确实存在，并不构成商业需求调研。

当前 V1 为 **implemented_pending_review**；V2 由根代理派独立评审后修正，作者不自签通过。实质 V3 的建议是可复用手势片段与接触感知拼接，解决“制作一个动作后如何编成一段新表演”的差距。代码与原创几何采用 [MIT License](LICENSE)。
