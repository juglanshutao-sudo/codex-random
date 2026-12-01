# Drill Register

用 KiCad 导出的 PTH 和 NPTH 两份 Excellon 文件核对刀径、孔数、槽端点和名义钻切相交。在同一坐标系中打开 SVG，回到 JSON 用输入行号定位原记录。报告面向送厂前的复核，由制造商的孔径与公差规则决定最终生产约束。

## 运行

使用 Python 3.10 及以上。主程序仅依赖标准库。

```sh
python drill_register.py \
  --pth examples/alignment-PTH.drl \
  --npth examples/alignment-NPTH.drl \
  --out my-check
```

读取 `my-check.json` 中按文件列出的刀、圆孔和槽数量、钻切外界、要素及诊断。用浏览器打开 `my-check.svg` 查看叠图。蓝色为 PTH，紫色为 NPTH，红色为诊断涉及的要素。JSON 中的 ID 对应输入角色和行号，如 `PTH:17`。SVG 中的要素标题包含相同 ID 和孔径。输出路径为同一前缀加 `.json` 和 `.svg`，已存在的文件会被保留。

退出码 `0` 表示已生成审计报告，`1` 表示输入或输出错误。CI 可传入 `--fail-on-findings`，有诊断时得到退出码 `2`，两份报告仍会生成。跨角色同中心线优先标为 `role-conflict`，同角色同中心线为 `duplicate-centreline`，其余按名义边界的相交和接触分为 `overlap` 和 `touching`。净距为两中心线的最短距离减两半径之和。

通过 `--minimum-clearance-mm 4` 同时报告大于零且低于 4 mm 的净距，等于阈值时通过。默认阈值为 0，输入可含最多八位整数和十二位小数。精确平方距离决定分类，JSON 中的净距以浮点数保存，包含微小正负值。请使用对应板厂规则设置净空。

## 输入约定

在 KiCad 中选择 Excellon、分开输出镀孔与非镀孔、十进制零格式。两份文件需使用相同的原点和镜像设置。支持毫米或英寸、G85 槽、KiCad 的单段直线路由槽、有角色标记的常规头部，以及由调用者指定角色的最小头部。两份样例来自同一块原创演示板的真实 KiCad 导出。JSON 采用源文件的笛卡尔坐标，SVG 按通常的显示方向翻转纵轴。

报告表示名义钻切，不读取板框、铜、设计制造容差、盲埋孔、通用零抑制坐标或多段路线。编辑前后结果的比较需考虑英制输出时已有的舍入。空文件能审计，合并镀孔文件、未知工具、矛盾角色、矛盾单位和未声明绝对坐标的钻切会报错。两份最小头部的角色和原点需调用者核对。

## 需求与对照

- KiCad 9 的钻孔导出提供分开镀孔文件、绝对坐标、零格式、单位和两种槽表达。实际使用本机 9.0.2 CLI 导出，并核对 9.0 分支写出器的 `G85`、`M15/G01` 和文件角色标记。 [KiCad PCB 编辑器手册](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html) · [KiCad 导出器源码](https://github.com/KiCad/kicad-source-mirror/blob/9.0/pcbnew/exporters/gendrill_Excellon_writer.cpp)
- Eurocircuits 的钻孔指南区分 PTH、NPTH 与槽。按文件复核镀层归属及叠图的需求据此提出，其实际制造公差仍由板厂决定。 [Eurocircuits 钻孔指南](https://www.eurocircuits.com/technical-guidelines/pcb-design-guidelines/drilled-holes/)
- Gerbonara 支持 Excellon 和 SVG，并提供钻击与线段的几何模型。实际使用其 1.6.3 解析器核对样例几何。Drill Register 聚焦同一对 KiCad 文件的角色诊断和基于行号的报告，支持文法较窄。 [Gerbonara 文档](https://gerbolyze.gitlab.io/gerbonara/)

## 证据

- [真实输入板与钻孔文件](examples/)
- [JSON 报告](evidence/sample.json) · [可直接打开的 SVG 叠图](evidence/sample.svg)
- [4 mm 阈值报告](evidence/clearance-4mm.json) · [同阈值叠图](evidence/clearance-4mm.svg)
- [独立评审及复验状态](review.md)
- [交叉解析结果](evidence/gerbonara-comparison.txt) · [迭代和复跑说明](ITERATIONS.md)

```sh
python -B -m unittest -v
```

可选的独立解析器验证。在单独的 Python 虚拟环境安装固定版本后执行。

```sh
python -m pip install gerbonara==1.6.3
python -B verify_with_gerbonara.py
```

样例源文件为本项目原创。主程序无第三方运行依赖，Gerbonara 作为可选复验工具单独安装。
