# P10 独立复验 · 折痕顶点诊断

**通过本次独立研发验收。** 评审 `/root/practice_review`，未参与实现。项目 `20261201-7ef6eccb27-P10`，V3 复验快照 `a4f284d71e04136394bcf2b3414084ae88714700`，26 个目录文件与 Git 归档逐字节相同。Linux x86_64、CPython 3.12.14，2026-12-02 UTC。

- **P10-01 关闭。** 重新从 `examples/pair.fold` 构造 10⁻⁶ 尺度并平移到 (999999999999,999999999999) 的输入，用 `python census.py FILE --cap 32 --index 17 --export OUT --json`。导入报告与常规坐标报告逐字段相等，完整输出全部 32 个候选。用 Decimal JSON 独立重读，所有导出的坐标数值完全等于源输入。重开 OUT 仅得指定 `VMMMMVVBBBBBBBBBB`，真正重复时验证器仍拒绝。
- **P10-02 关闭。** `printf '%s\n' '{"sectors_deg":[30,30,70,70,80,80],"assignments":["M","M","M","M","V","V"]}' | python census.py - --json`，现为 1 节点矛盾，无候选。见证给顶点 0、原边 0/1/2，三条山折超过容许的 1–2 条。独立旋转六个索引起点，结论不受缝口影响。平台识别用精确角相等或射线签名认定同角，并用容差判断两侧是否严格变大。 [Hull 定理 4](https://www.researchgate.net/profile/Thomas-Hull-2/publication/220620720_Counting_Mountain-Valley_Assignments_for_Flat_Folds/links/53f47f3f0cf2fceacc6e84ad/Counting-Mountain-Valley-Assignments-for-Flat-Folds.pdf)
- **核心操作。** 在普通 `examples/pair.fold` 以 `--cap 2 --index 1 --export OUT --json` 导出、重开，唯一候选仍为 `MMMVMVMBBBBBBBBBB`，拓扑未改。再次尝试同路径以 2 失败；`--nodes 1` 留 `undetermined` 与 `complete=false`。规定的原始矛盾例仍能定位跨两个内点的首条共用边。
- **命令与限制。** `PYTHONDONTWRITEBYTECODE=1 python verify.py` 退出 0，包含 1,458 份平台部分分配、精确与近等角、FOLD 缝口平台及正常搜索。结论针对声明的必要条件和支持的 FOLD 子集；物理层次与全局可折性仍未知。研发复验范围截至所引提交。
