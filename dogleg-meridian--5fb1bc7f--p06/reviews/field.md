# Dogleg Meridian 独立实用评审

## V1 · 轨迹计算通过，单文件现场交接有一项待修正

冻结提交 `7d6e62f7197a8f2f0b0e1416c92b4154f0c17dd6`。以 `git archive 提交:dogleg-meridian--5fb1bc7f--p06` 提取源码，在 Python 3.12.14 运行。复核脚本 [check-v1.py](field-evidence/check-v1.py) 与 [终端实录](field-evidence/v1.txt) 可从项目根运行 `python3 /实际路径/check-v1.py` 重现。

独立对照 Equinor 公布的 F-1 末五行。MD、井斜与格网方位三列一致。取公布的 true/grid 方位差 0.948072°，旋转并平移网页 N/E 到本段首站原点，复核各站 N/E/TVD；相对网页出版小数，五站各轴的最大差 0.00000055 m。这个数字仅反映对出版数值的重现。90°水平弧的中点 N/E 与半径 200/π m 的解析解一致，180°及 179.9999999° 均报告站段并拒绝。CSV 原件与仅重开 JSON 的重复/非排序深度查询逐字节相同，越界批查询保留原导出，改动档案一站后摘要检查拒绝。也实际用带回车的自由文本导出、重读，有五条完整记录。[Equinor F-1 示例，第 7 节](https://equinor.github.io/geodetic-engine/dev/examples/notebooks/welltrajectory_examples.html#a-real-well-volve-f-1)

**F06-1　示例档案可离线重算，但单独交接后无法回到原始实测资料。** 按 README 的 save 命令生成 JSON，只将该文件交给接手者。数据来源字段仅有 volve-f1.csv、其 SHA-256 和 frame 中描述基准的文字。没有来源 URL、Volve 合作伙伴署名或本项目来源说明指定随再分发保留的许可链接。提供下载的 evidence/field-archive.json 有相同缺口。缺失字段可直接在脚本末尾的输出中核对；dogleg.py 的 read_survey 创建档案时只写四个键。所需信息已在 examples/SOURCES.md 中，因此修复可沿用现有材料，不需要联网。验收应让采用项目声明流程制成的 Volve 交接包离开项目目录后仍能定位该实测表，并保留来源声明；继续读取既有 V1 档案、对改动后的来源材料进行完整性核验。范围是文件可追溯性，此次未审查法律义务。

**V3 能力目标。** 资料员应能把另一份现场控制点坐标同计算轨迹比对，逐个 MD 输出 N/E/TVD 差值、距离和超限站段。用公开五站验证坐标框架，另注入可手算的东向偏差，检查是否定位到具体测深。北向、单位或基准不一致时，应说明无法直接比较的原因。
