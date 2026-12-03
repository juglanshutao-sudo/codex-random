# 开发记录

## V0 · 像素掩模实验

目标是在实现坐标算法前取得验收样例的独立真值。对四个矩形构造二值像素阵列，按裁框取样、2×2 块降采样、将行列顺时针转置，最后扫描所有点取外接框。脚本与逐例点数见 [v0_probe.py](evidence/v0_probe.py) 和 [v0_raw.json](evidence/v0_raw.json)。

运行 `python -B evidence/v0_probe.py` 得到标准框 125,20,10,30、部分裁切 135,0,10,15、完全裁切空框和身份映射 7,3,13,9。此阶段只验证整数栅格，尚未读取 XML、Manifest 和物理单位。

## V1 · 命令行转换和文件验收

目标是让馆员用已有配准记录，从真实 ALTO 生成可重开的 IIIF 标注页。新增标准库 CLI、精确分数投影、Manifest 单图绘制校验、显式单位换算、缺页及裁切诊断。原创试印页经 Tesseract 输出 ALTO，经 Pillow 生成实际显示图。demo 保存可重开的 JSON，evidence 保存真值、测试日志、像素对照及异常导出。

运行 README 中的转换命令结果为 2 行写入、2 行完全裁切，待处理为零。10 个 unittest 均通过，独立栅格覆盖四种旋转、两种镜像、随机坐标共 256 例。对已发布 PNG 再测得到两个框与墨迹外接框完全重合，2310 个深色像素均命中。13° 的独立异常夹具退出 3，仅生成待处理记录。已有标注页重复转换的 ID 和 Manifest 引用均已复核。

保留的边界包括单图、矩形绘制、明确来源和单位。材料来自自制试印页；未实测远程馆藏或第三方查看器。本阶段提交给独立评审。

## V2 · 修复数组动机的单图判定

独立评审在同页两个 painting 中把第二个写为动机数组，V1 忽略该图并错误写出 2 行；对单图的合法数组又错误地整页挂起。修改前重放评审原脚本记录在 [v2_before.txt](evidence/v2_before.txt)。

现在先校验动机结构，再在 Canvas 的全部内嵌 painting 页中计数。单数组或多动机单图均正确写 2 行，第二幅绘图跨页或同页出现时整页转为待处理、写 0 行、没有失效标注链接。增加非绘制数组旁注、错误动机和跨页双绘制反例。V2 重放原脚本及当阶段 14 项测试见 [v2_after.txt](evidence/v2_after.txt)。边界仍是单幅静态图加矩形绘制关系。

## V3 · 对接结构化 Canvas 选择器

Presentation 3 支持以 SpecificResource 和 FragmentSelector 指定绘制位置。V2 仅识别 URI 字符串，导致几何完全可知的两页均挂起。[调整前输出](evidence/v3_before.json)

增加对整页 Canvas 引用及单一像素 FragmentSelector 的配准。核对 source 与当前 Canvas ID，复用已有裁切与旋转投影。细化选择器、多选择器、时态及其他选区约定保留人工复核。加入 [双页输入](examples/structured/manifest.json)，对同一发布 PNG 改用两种 Canvas 引用、两处贴图偏移。配置省略重复的绘制位置。

新成品输出 4 个互异标注 ID、4 个完全裁切行、0 页待处理。直接重开 [Manifest](evidence/v3-demo/manifest.json)，沿 ID 解析两份真实标注页和 PNG，第二张 Canvas 的行框相对第一张左移 13、下移 20。每页两条原文对应的墨迹像素为 1161、1149，遗漏 0。复现用 `python -B evidence/v3_reopen.py`，见 [实测明细](evidence/v3_reopened.json)。[17 项测试](evidence/v3_tests.txt)和[最终代码重跑原独立脚本](evidence/v3_replay.txt)保留了旧输入、单图数组和双图的结果。此轮复核覆盖本地静态资源装载及绘制位置，未验收 Clover 或 Mirador 的具体版本。
