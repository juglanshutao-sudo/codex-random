# 立项与门槛 · 2026-12-02

对象是交付双面贴装清单的工程师。选取每面有名字且可在两份表中追溯的两个基准和一个离线基准，核对单位、旋向与封装零位依据，运行比较，再用位号、原始行号和叠图回查厂方文件。两点恰能确定两类不同手性；第三点若靠近基线或量测有误，必须允许无解或多解。方向向量随刚体变换，旋转一律模 360；若封装零位缺少依据，应返回待查。孔槽检测 Drill Register 与像素地理配准 raster-footfall 都没有按位号、物理层和封装零度核对交付清单的工作流。

## 外部工作依据

- KiCad 8.0 PCB Editor「Component placement files」，条目 1613–1632。可分别或合并导出顶底面，ASCII/CSV 可选单位与原点，底面 X 可选择取负。这里接纳导出表并复核实际视图；尚不能打开 Gerber X3 或板文件。[KiCad](https://docs.kicad.org/8.0/en/pcbnew/pcbnew.html#component_placement_files)
- JLCPCB「Pick & Place File for PCB Assembly」，字段清单及样式 217–231。厂商要求位号、中点毫米数、层与逆时针角。这里能读标准文本列；厂商还接受电子表格，并实际决定器件库旋转约定。[JLCPCB](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly)
- Opulo「Board Validation」，导入 FTP 位置文件、指定 FID1–3、运行扫描、在第二处实地核对十字线。实际文件包含 40 个电阻、40 个 LED、3 个基准。这里做交付前文件复核，缺少摄像机/工装的物理确认。[操作手册](https://docs.opulo.io/openpnp/v4-2/validation/board-validation/) · [原始文件](https://github.com/opulo-inc/lumenpnp/releases/download/v4.1.0/ftp-top.pos)

以上为 2026-12-02 查读的工作流事实。从多个坐标约定和相机二次核验推断，制造前对两表留下可追溯差异有用。未取得工厂返单或用户访谈，示例 CPL 是标明的受控重编与故障注入。V0 先锁定两点不足以选择手性的风险，独立点相差 14 mm，可以推翻错误候选。

## V1 验收

按毫米/英寸还原；保存每面两种变换、基准残差、坐标、面别、方向、缺项及待查清单，生成两面可放大 SVG。用手算非对称双面板检验镜像、底面移动 0.5 mm、极性件 90°、封装偏置、错层和缺失。退化三点须停止判定。真实上表走同一程序。Python 3.10+ 标准库，原创源码以 MIT 发布；上游数据与许可见 fixtures/opulo。
