# P14 V3 最终独立评审

**结论：pass。原 P14-CR-001 与 P14-CR-002 均由原评审者用原始输入重新执行并关闭。** 未发现仍需修复的 Critical/Important 问题。

## 身份与绑定

评审者 `/root/review_creative`；角色为独立创作、交互与数值几何评审。未参与生产实现，没有改生产代码、作者旧证据或 Git。评审源码为本地不可变提交 `cbcea2c86cde822fff9ebeae9ee59edda94204f1`，项目树 `e6a8ed80d5a8c895aab1864f818a968a2387d171`；canonical `reviewed_source_sha256 = 2eda0a10777512c1997b4032547a3e7e59931999e1564e07476bfdae61040ae2`，192 个生产文件均与工作区逐字节匹配。采用 root 的 `source_manifest.py`，排除项仅为其约定 bookkeeping/review 文件。绑定命令实际 exit 0，详见 `creative-v3-evidence/source-binding.json`、`working-tree-check.json` 与完整 payload。本报告不代替 root 的远端推送核验。

## 范围及历史边界

阅读批次 REVIEW/P14 约定、公开 README、V3 编排语义、CLI、导出所有权检查、审计/IK/组合实现和相关测试。两次环境丢失之前的 V1 实际体验与日志遗失已写在旧报告中；本报告没有恢复或伪造旧日志。以下结论均有本轮新输入、实际命令输出与计算结果支持。V3 公开工作流 README 先于新图查看，故这里不声称新的盲视觉评审。

## 原缺陷关闭

| Finding | 原始输入及实际新结果 | 邻域验证 | 状态 |
|---|---|---|---|
| P14-CR-001 / Important | 取原 wave 第一个合法姿态，分别将 right_arm.residual 与 frame.rotation 改为 JSON NaN；两条 `pinjoint audit` 均 exit 2，明确 forbidden JSON number | Inf 点坐标、bool residual、缺 rotation 拒绝；有限关节点位移导致几何 audit exit 1；原姿态 exit 0 | closed |
| P14-CR-002 / Important | 原 unrelated manifest 与同一 precious.txt 夹具；`render --fps 1 --formats sheet --force` exit 2，目录前后每个 SHA 完全一致 | 完整自有导出可成功覆盖；混入 foreign 文件/空目录、修改已生成文件、symlink、manifest 越界路径各 exit 2 且全部原文件保留 | closed |

精确输入在 `run-03/{nan-residual,nan-rotation,foreign-directory}`，实际 argv/退出码/UTC 时间/耗时在 `run-03/commands.json`；stderr/stdout 分别保存。第一轮同样的缺陷回归证据也保留，不覆盖 V1 历史。

## 实际编辑与保存重开

从 step 提取 root/rotation/双腿动作，wave 提取双臂，实际 `clip-key` 修改一个标准化末端键；以 changed visitor rig 建立 9 秒 plan。实际新增三个 layer：6→4 秒的行走并 hold/导入接触，5→3 秒的 .8 权重问候及渐入渐出，后段 .18 权重 additive 回声。plan 嵌入 clip，后续改变外部 clip 文件不会静默改变既有 plan。

`compose → plan-reopen → compose` 后 plan JSON 值完全相等，编译 recipe 字节相等。24 fps 完整渲染 216 帧，范围 `[1.1,3.3)` 渲染 53 帧；每个范围姿态与完整前缀求解的相同 global frame 精确相等，范围 replay 也相等。全部范围 SVG 与完整对应 SVG、重放 SVG 字节相同。审计 exit 0。

这是新的实际作者工作流，不是只调用 owner 的测试。为方便保存，三次工作流的 SVG 原始字节已无损归入各 run 的 `workflow-svg-evidence.zip`，每个成员有 SHA/长度索引；原命令路径可由索引和 ZIP 恢复。生产 SVG 未更动。

## 独立 oracle 与失败边界

评审者独立写出标准化目标的解析期望：非零 30° 躯干旋转、改变链长与锚点、left_arm→right_arm 映射、2→4 秒线性重定时、smoothstep 渐入、replace 后 additive、以及 hold。八个时点使用手写 sin/cos 和线性插值计算，没有调用生产插值/旋转作为 oracle。最大任务坐标误差 `4.440892098500626e-16`。

额外确认导入接触的 release 区间确实覆盖底层接触；权重 0 取消此拥有权并恢复底层接触。接触冲突默认 `compose` exit 2，预先存在的输出及未创建 report 保持不变；显式 later 策略给出 4 个冲突并 `diagnostics_passed=false`。不可达片段的末端残差 `1.3860161629675396`，实际 check exit 1，未伪装成可行结果。

前两次新用户流程故意/实际插入了远离密集相邻键的大幅值 (.67,.62)，分别在 8 与 24 fps 触发连续性诊断，最大步长 .282694 与 .309180。review harness 原先假定 audit exit 0，因而停止；这属于评审预期错误，**不是被隐藏的产品失败**。保留两个失败 driver 日志和全部 CLI 输出后，将键改成邻近原 (.86949,.38907) 的 (.88,.40)，得到上述通过流程。工具如实暴露尖锐编辑的效果，没有全局自动平滑承诺。

## 几何与实际媒体

从真实保存点独立重算骨长、世界锚点、每节角限、脚锁和目标残差，没有拿生产 audit 的指标当 oracle。作者最终 216 帧和评审者新 216 帧均满足：最大骨长误差 `3.3306690738754696e-16`，锚点误差 `4.965068306494546e-16`，脚锁误差 `7.108895957933346e-16`，角限超出 0，报告 residual 重算差 0。

| 实际全解码文件 | 帧数 | 时长 | 尺寸/fps |
|---|---:|---:|---|
| wave | 120 | 5 s | 1000×720 / 24 |
| bow | 120 | 5 s | 1000×720 / 24 |
| step | 144 | 6 s | 1000×720 / 24 |
| V3 performance | 216 | 9 s | 1000×720 / 24 |

每份 ffprobe 和全片 `ffmpeg -f null -` 均 exit 0；字节 SHA 存在 result。V3 视频 SHA `41871db5b0067231422f7cc4e30b20d443a1be6eadb21b8ec1efeecc26d5aebb`。实际打开最终 contact sheet，以及从 MP4 新解码的 0/31/61/92/154/184/215 帧。米色舞台、珊瑚躯干和蓝色肢体保持清晰，问候、横向行走、后段侧身鞠躬可辨，脚部交叉是图形化姿态；没有把它解释成角色碰撞认证。标题/角色未观察到裁切。解码七帧拼图的第八格黑底来自 reviewer tile 布局，不是片中黑帧。**此处证明全片成功解码并观察多个时点，不声称实时播放。**

## 测试及限制

原完整 unittest 套件本轮实际 exit 0，输出在 `run-03/owner-tests.*`；它是补充作者回归，独立依据为前述原创 oracle、原缺陷触发器、外来目录保全和真实编排流程。本轮也没有声称验证拖动 GUI、外部编辑器插件或所有不可达链的普遍收敛。按 FPS 与事件点烘焙的任务曲线在网格间仍是已声明近似；有限帧连续性检查不是全时间证明；显式接触政策可能牺牲根位移和作者末端目标，这些诊断保留可见。最终作品达到 brief 规定的 CLI/JSON 编排工具及原创动画交付范围。
