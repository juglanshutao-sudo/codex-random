# P15 独立初审 V1 — 事故后历史重建记录

**本文件由原独立评审员重建。历史初审结论为 `pass`；当前恢复版的完整最终验收尚未完成。**

2026-12-02 执行文件系统第二次丢失，原先已实际完成的 creative-v1 报告及所有评审员新建 raw 日志未进入远端并已丢失。本记录依据同一评审员的此前真实执行及保留对话重建，不把历史操作称作本轮新执行，也不捏造已不存在的证据路径。现在重新生成的 recovery-source-* 仅证明当前字节绑定，不补足旧功能日志。

## 身份与版本

评审员 `/root/review_creative`；独立创作/交互/技术边界评审；**未参与实现**，只写 creative-v1*。历史审阅提交 `232a981f5040e809bd32fcb35ebc4169e627021e`，项目 tree `bf520231f71635c66c8ab44ddff39895b9b7b873`，canonical reviewed_source_sha256 `cf21c6fdc724ee7d0a2fd99d2316fe0269fee8aa11ced84f00ccd50c99e81424`。历史版本绑定曾在原环境实际执行并核对，但旧 manifest 文件也已丢失。

本轮只读核对当前固定提交 `a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c`，项目 tree `5d45eed74c14fe04b60350ef5c9bd476268ffe10`，canonical SHA256 `1a943b6a6dd89fd92f5e2d2ec6e205bed61893455f0fd11d2af0023405b95810`，检查 127 个当前绑定文件与工作树完全相同。当前与历史 canonical SHA 不同（当前恢复附件范围与历史不完全相同，不视为等价全交付）。新的绑定和工作树检查保存在 `creative-v1-evidence/recovery-source-payload.json`、`recovery-source-binding.json`、`recovery-working-tree-check.json`。

## 此前实际初审结果：pass，无 Important/Critical

此前先打开 changed-key/assembly-atlas 与 paired-slide/film-contact 并记录初见，才读作者视觉说明。之后实际看过三套 piece-catalog（3+4+4 共 11 个导出件，部分形状在相关设计间共用）、Apprentice 的 Blender 海报、Changed-key 的解码接触表、自己修改作品的新图册和本次独立解码的两片中途抽件帧。群组 A+C 的下移编号清晰，低位 C 没有被裁掉，B 首抽空间和最终回装可读。没有声称 11 件都是唯一形状，也没有声称实时播放影片。

此前真实 CLI 流程：init paired-slide → inspect 格层 → solve → revise 首件 B/min-level 3 → edit 将 (0,0,0) 从 D 转至 C 并改为 pitch 10 mm/inset 0.15 mm → 新进程重开 → solve/validate/compare → export/mesh-check/render。A 首抽2与B首抽3均真实求得；修改后旧 trace 退出1，非法不连通 edit 退出2且配方字节不变；向非空目录重复 export 退出2且原manifest不变；--nodes1 明确 unknown；把群组动作篡改为单件A遭碰撞拒绝。25/25 测试通过；原测试代码未改，只把临时目录分配限定在评审空间。

独立于生产碰撞函数，评审写了 t∈[0,1] 的连续区间相交 oracle，跨整个平移段而非仅测端点，逐步维护活动零件/偏移与分离平面，随后把动作完整反序执行。Apprentice/Paired/Second-key 含逆向盒对检查数为2456/4752/6798，均无正体积碰撞，最终所有偏移精确归零。另用集合占据的独立 BFS 枚举，得到首抽最短层级 A/1、A/2、B/3。Apprentice 初始只有 A −Z 或等价补集 B+D +Z；另两设计初始只有群组 A+C −Z 及补集 B+D +Z，严格递归前缀分别为1/0/0。没有把群组预移与严格递归混淆。

从实际二进制 STL 解析全部11件，独立重算有限顶点、非退化面、每条无向边恰有两个反向面、每顶点link单一环、单连通边界与正体积。另从体素坐标分区积分 whole-piece L∞ erosion 的体积，确认不是会断开桥接的逐体素缩小。最大原始 STL 包围盒误差约1.0682e-6 mm；默认12mm pitch/0.12mm inset/0.24mm gap，名义48mm整体的最大实件尺寸47.76mm。Paired A 独立侵蚀体积16630.258176mm³，STL体积16630.261057mm³，符合float32误差。

自己新导出的4件也做同一独立核对；真实运行 OpenSCAD 将新 A.scad 输出为二进制 STL，再独立回读，体积9438.971745mm³，拓扑/尺寸通过。两影片全部解码退出0：1100×760、12fps、200/232帧，16.666667/19.333333秒，无音频。初次抽帧脚本忘转义FFmpeg filter逗号，退出8；这是评审脚本错误，修正后实际成功，不是产品缺陷。

以上旧独立脚本、日志、输入、输出图片/STL与结果JSON均已在事故中丢失。不得声称历史文件仍存在或以本段叙述替代可重跑证据。本轮没有重新生成或重新观看这些丢失附件。

## 限制与后续

历史 findings=[]。数字几何检查不等于实际打印、装配摩擦、强度或材料公差合格；运动模型只有整数轴向平移，无旋转或弹性。最短性结论只属于明确的离散动作集合。部分原二进制附件仍待主智能体恢复，当前最终验收仍未完成。后续可恢复搜索应绑定配方/求解器版本、frontier/visited/父链和预算，保持 unknown 语义；该实质 V3 需新的独立完整复验。
