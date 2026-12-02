# P14 独立初审 V1 — 事故后历史重建记录

**本文件由原独立评审员重建。历史初审结论为 `changes_required`；当前恢复版的完整最终验收尚未完成。**

2026-12-02 执行文件系统第二次丢失，原先已实际完成的 creative-v1 报告及所有评审员新建 raw 日志未进入远端并已丢失。本记录依据同一评审员的此前真实执行及保留对话重建，不把历史操作称作本轮新执行，也不捏造已不存在的证据路径。现在重新生成的 recovery-source-* 仅证明当前字节绑定，不补足旧功能日志。

## 身份与版本

评审员 `/root/review_creative`；独立创作/交互/技术边界评审；**未参与实现**，只写 creative-v1*。历史审阅提交 `232a981f5040e809bd32fcb35ebc4169e627021e`，项目 tree `96a20c7a563a9ae9ee06f258d6d58a74f3a3060f`，canonical reviewed_source_sha256 `9c41d9b021247018779ccc04178378786c18b279497083bc512915e42126e0e2`。历史版本绑定曾在原环境实际执行并核对，但旧 manifest 文件也已丢失。

本轮只读核对当前固定提交 `a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c`，项目 tree `96a20c7a563a9ae9ee06f258d6d58a74f3a3060f`，canonical SHA256 `9c41d9b021247018779ccc04178378786c18b279497083bc512915e42126e0e2`，检查 78 个当前绑定文件与工作树完全相同。当前与历史 canonical SHA 相同。新的绑定和工作树检查保存在 `creative-v1-evidence/recovery-source-payload.json`、`recovery-source-binding.json`、`recovery-working-tree-check.json`。

## 此前实际初审结果：changes_required，2 项 Important

此前先实际打开 step/contact-sheet、wave-decoded、bow-decoded 并记录初见，才读作者审美取舍。圆铆钉与刚性剪纸部件使关节归属可辨，挥手、单脚释放与着地的轮廓清楚；bow 中段更像侧身献礼，与后来读取的 bow/offering 目标相容，没有以风格偏好阻塞。实际看了自己编辑后的蓝图舞台接触表，标题、抬臂姿态与阶段提示生效。这些此前评审生成图与原观察记录已丢失；作者交付图目前仍保留，不冒称这是本轮再次查看。

此前真实完整作者流程：init step → 改 right_arm 在 1.375 秒的目标 → 改舞台/画布 → 保存/inspect → 8fps 全部 6 秒渲染 → [1.1,3.3) 区间渲染 → replay 重开。完整 48 帧、区间 18 帧；区间 poses 与完整前缀求解的子序列完全相同，replay poses 和 representative.svg 字节相同。非法删除唯一 root 关键帧退出 2，目标文件字节不变。区间 audit 使用明确的 --step-limit 1.0，不冒称默认 24fps 阈值适用于任意低帧率修改。

此前 13/13 测试通过；另独立从三段共 384 帧序列重算骨长、角限、躯干锚点和源接触区间，不调用生产 audit/solver。最大骨长误差约 3.34e-16、锚点 4.58e-16、接触 7.17e-16、角限违反 0。两段长度 1+1、目标 (3,0) 的不可达解析残差为 1.0，实际相符。三段 MP4 完整解码退出 0：1000×720、24fps、120/120/144 帧（5/5/6 秒）。没有声称实时播放观看。旧命令 JSON、标准输出、独立脚本和复现输入全部丢失；本段只保存历史事实。

### P14-CR-001 — Important / open

位置：pinjoint/audit.py 的 audit 及 CLI poses JSON 读取。此前分别把合法 wave 首帧 right_arm.residual 或 frame.rotation 改成 NaN，两个真实 audit CLI 均退出 0，passed=true 且所有 checks=true。仅校验了部分字段有限性，max 运算吞掉 NaN 误差，不能诚实认证损坏姿态。原始 384 帧几何另行复核正确，不意味着原成品含 NaN。预期所有必需数值字段有限且类型/结构完整，非法 JSON 数值被拒。责任人 /root/p14；本轮将在当前冻结源重新建立触发器与证据。

### P14-CR-002 — Important / open

位置：pinjoint/export.py 的 --force 目录归属判断与事务替换。此前评审安全目录只有普通其他应用 manifest.json 和 precious.txt；真实 render --force 退出 0，precious.txt 被删。保护只检查 manifest 文件存在，不识别 Pinjoint 格式和归属。预期写入前拒绝无关/损坏 manifest，并保守处理未归属文件。责任人 /root/p14。此前探针只操作评审假数据，无真实用户文件；原证据丢失，本轮将重新建立。

## 限制与后续

这是 JSON/CLI 动作编排工具，未承诺 GUI、重力、平衡或碰撞。片段复用和与脚锁一致的局部手势编排可拓展能力上限，但不冒充已经实现的 V3。两项 Important 需对修改后的固定源独立复跑原触发器，不能由作者自测预先关闭。
