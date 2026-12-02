# P09 独立复验 · 名字织谱

**通过本次独立研发验收。** 评审 `/root/practice_review`，未参与实现。项目 `20261201-7ef6eccb27-P09`，V3 复验快照 `a4f284d71e04136394bcf2b3414084ae88714700`，41 个目录文件与 Git 归档逐字节相同。Linux x86_64、CPython 3.12.14、Inkscape 1.4，2026-12-02 UTC。

- **P09-01 关闭。** `python warp.py name "$(python -c 'print("W"*64)')" OUT` 后独立实际渲染 `inkscape OUT/plate.svg -w 800 -o LONG.png` 并查看。64 个 W 按 25/25/14 换行，完整出现在 800×830 版面。Inkscape 查询最右端为 x≈630.94，比右边距 x=760 小。三行纵向范围 y≈70.23–133，给下方组织图保留空间。另用 `python title_check.py DIR` 复查拉丁、全汉字和混排的导出与配方重开。
- **核心操作。** 使用原审查的独立 `AAAA`、A–D 分组与脚序 `[1,2,3,4,1,1]` 建案，再 `python warp.py reopen OUT/plate.svg RECOVERED`。五件输出文件逐字节相同，同一非空目录拒绝写入。以三周期铺开核对每条经纬线前后面浮线，符合全部记录，跨缝含无穷项共 12 条。
- **工作单。** 独立 Inkscape 渲染并查看 `OUT/loom.svg`，也查看提交中 `evidence/seam-worksheet.png`。新的 L 形图可看出实际端位、插桥、片号以及底部起的踩踏序。以 SVG 方格复读 `[1,2]` 四次穿综和 48 个正面格，配色与导出 Boolean 图逐一吻合。浮线一栏能从经线第 1 端定位为第 4–6 纬后接下一周期第 1 纬，其中 4 个交叉；两个无限续接样本也有清楚的面向和位置。
- **命令与限制。** `PYTHONDONTWRITEBYTECODE=1 python verify.py` 退出 0，报告 416 个工作单格和 11 个周期见证。渲染到文件及五文件重开已查。织物实际垂坠、张力及上机试织无实测，超宽谱适用缩放或分幅打印。研发复验范围截至所引提交。
