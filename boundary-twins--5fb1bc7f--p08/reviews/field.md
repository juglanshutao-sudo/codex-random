# Boundary Twins 独立实用评审

## V1 · 暂缓通过

冻结提交 `9356affb79a982f7722700d6187e58ecbe5e75ce`，用 `git archive 提交:boundary-twins--5fb1bc7f--p08` 提取。环境为 Python 3.12.14、GEOS 3.13.1。可在项目根执行 `python3 /实际路径/check-v1.py /实际路径/02_gbXML_Revit_Files.zip`。省略最后一个参数可用随包提取件复现反例。[脚本](field-evidence/check-v1.py) · [实录](field-evidence/v1.txt)

核对 ASHRAE RP-1810 官方案例 02 的用途，从本批缓存的发布压缩包独立解出原始模型，成员摘要为 2a24a460d0b26efb606ee37f07067f5e63fc0bde38a424f38322a6c0b40dccad。分别扫描完整模型和提取件，13 张面的详细记录完全相同。界面 aim0194 的面积与 10 ft × 10 ft 手算的 9.290304 m² 一致。执行 scan、同时导出 JSON/CSV、show 重开、已知错邻及漏邻的变体和损坏输入，退出码符合说明。[官方测试目录，第 2 项](https://gbxml.org/TestCases_for_GreenBuildingXML_gbXML.html)

**F08-1　双侧共同残余超限仍标为完整。** 对 1 m² 的墙，左侧闭合房间覆盖 y∈[0,0.994]，右侧闭合房间覆盖 y∈[0.006,1]，两者都覆盖 z∈[0,1]。面积容差设为 0.01 m²。各自残余 0.006 m²，共同残余 0.012 m²。报告数值正确，但状态 matched_interior、flags 为空。audit.py 在 analyze_surface 中只用逐房间残余判断 partial_coverage。下一版应让投影共同交集的残余也进入判定；把两道缺口放到同一边时，共同残余回到 0.006，仍应容许该面通过。

**F08-2　每房间一行的 CSV 漏掉未知房间。** 将 aim0194 的第二个空间引用改为 ROOM-404。JSON 的 declared_only 包含 ROOM-404，CSV 的 room 列仅有 aim0030、aim0090。错误名称仍藏在重复的 declared JSON 文本里，按 room 列筛选找不到。twins.py 的 csv_report 只遍历已成功构建的 rooms。验收应为声明但未知的房间输出明确记录，几何未知留空，保持另外两个真实几何候选。

**V3 能力目标与基线。** 将官方隔面完整复制，仅赋不同 Surface ID，不增加房间面。V1 把两份都标为 matched_interior，均无标记，按记录汇总便得到 18.580608 m²。建议增加跨 Surface 的重复使用检查，指出两面 ID、共享房间和重复计入的面积。可用同面逆绕序、部分重叠及只共边的合法分片区分整面重复、部分覆盖和正常接缝。

## V3 最终独立复验 · 通过

最终冻结提交 `a2f94abe5b8d6652dcb77d33f44f7c2c88d006ad`，按提交和项目目录独立解包，在 Python 3.12.14、GEOS 3.13.1 运行。F08-1、F08-2 均已关闭。0.01 m² 容差下，错开缺口的 0.012 m² 共同残余现为 partial；同侧缺口的 0.006 m² 仍判完整。未知的 ROOM-404 在 CSV 的 room 列单独出现。重新提取发布压缩包中的原始 XML 后，其 13 面与几何提取件逐面一致。官方双空间案例中 9.290304 m² 的完整隔面副本，现准确报告 9.290304 m² 重复。[原审反例与公开模型重跑](field-evidence/v3-replay.txt)

另从官方隔墙构造三张重叠、三张仅共边和两层嵌套三种新情形，并反转部分面绕序。三道宽度 60% 的带分别覆盖 [0,0.6]、[0.2,0.8] 和 [0.4,1]，原始总面积 16.7225472 m²，重复量 7.4322432 m²，净面积 9.290304 m²，符合一维并集手算；仅共边返回 0 个重叠对，内嵌副本返回 1 个完整重叠对和 2 个部分重叠对。所有面积差小于 10⁻⁸ m²。JSON 保存重开、V1 报告只读重开和 20 项现有测试均通过。通过范围针对可确认同一对房间和反侧关系的双侧面；未评价弯曲边界、开窗扣除和全楼模拟负荷。[独立脚本](field-evidence/check-v3.py) · [面积输出](field-evidence/v3-new.txt) · [套件输出](field-evidence/v3-suite.txt)

复现时从冻结项目根执行 `python3 /实际路径/check-v1.py /实际路径/02_gbXML_Revit_Files.zip` 和 `python3 /实际路径/check-v3.py`。
