# Boundary Twins 独立实用评审

## V1 · 暂缓通过

冻结提交 `9356affb79a982f7722700d6187e58ecbe5e75ce`，用 `git archive 提交:boundary-twins--5fb1bc7f--p08` 提取。环境为 Python 3.12.14、GEOS 3.13.1。可在项目根执行 `python3 /实际路径/check-v1.py /实际路径/02_gbXML_Revit_Files.zip`。省略最后一个参数可用随包提取件复现反例。[脚本](field-evidence/check-v1.py) · [实录](field-evidence/v1.txt)

核对 ASHRAE RP-1810 官方案例 02 的用途，从本批缓存的发布压缩包独立解出原始模型，成员摘要为 2a24a460d0b26efb606ee37f07067f5e63fc0bde38a424f38322a6c0b40dccad。分别扫描完整模型和提取件，13 张面的详细记录完全相同。界面 aim0194 的面积与 10 ft × 10 ft 手算的 9.290304 m² 一致。执行 scan、同时导出 JSON/CSV、show 重开、已知错邻及漏邻的变体和损坏输入，退出码符合说明。[官方测试目录，第 2 项](https://gbxml.org/TestCases_for_GreenBuildingXML_gbXML.html)

**F08-1　双侧共同残余超限仍标为完整。** 对 1 m² 的墙，左侧闭合房间覆盖 y∈[0,0.994]，右侧闭合房间覆盖 y∈[0.006,1]，两者都覆盖 z∈[0,1]。面积容差设为 0.01 m²。各自残余 0.006 m²，共同残余 0.012 m²。报告数值正确，但状态 matched_interior、flags 为空。audit.py 在 analyze_surface 中只用逐房间残余判断 partial_coverage。下一版应让投影共同交集的残余也进入判定；把两道缺口放到同一边时，共同残余回到 0.006，仍应容许该面通过。

**F08-2　每房间一行的 CSV 漏掉未知房间。** 将 aim0194 的第二个空间引用改为 ROOM-404。JSON 的 declared_only 包含 ROOM-404，CSV 的 room 列仅有 aim0030、aim0090。错误名称仍藏在重复的 declared JSON 文本里，按 room 列筛选找不到。twins.py 的 csv_report 只遍历已成功构建的 rooms。验收应为声明但未知的房间输出明确记录，几何未知留空，保持另外两个真实几何候选。

**V3 能力目标与基线。** 将官方隔面完整复制，仅赋不同 Surface ID，不增加房间面。V1 把两份都标为 matched_interior，均无标记，按记录汇总便得到 18.580608 m²。建议增加跨 Surface 的重复使用检查，指出两面 ID、共享房间和重复计入的面积。可用同面逆绕序、部分重叠及只共边的合法分片区分整面重复、部分覆盖和正常接缝。
