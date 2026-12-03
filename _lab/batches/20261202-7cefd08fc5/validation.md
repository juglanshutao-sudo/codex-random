# 整合验证与使用边界

启动器按槽位使用项目原生入口，可以在一个全新临时目录里运行项目的交付检查。网页入口使用本机回环地址；命令行入口直接执行随附样例。项目依赖分别见 README。整合验证所在的 Linux 环境配有 Python 3.12、Node、NumPy、SciPy、Pillow、ReportLab、PyMuPDF、Playwright、Chromium、FFmpeg 和 Gregorio 6.0.0。

每个槽位的最终实现提交、启动参数和复现命令在 [tracking.json](tracking.json)。每位实际评审的版本、试验输入、问题与关闭情况在 [reviews/](reviews/)。四个探索项目各由 A、B、C 三位评审分别承担已有工作、方法实现、独立复现职责。P05 由 A 审查，P06 由 C 审查，P07–P09 由 D 审查，P10–P12 由 E 审查，P13–P16 由 F 审查。六位评审均未修改受检项目的实现。

## 可复现的整合检查

从本批目录运行：

```sh
python3 experience.py P09
python3 run_checks.py P09
python3 build_report.py --check
python3 verify_index.py
```

在仓库根目录运行 `python3 _lab/catalog/build.py --check` 可核对全仓派生索引；需要完整 checkout 或包含所有项目元数据与历史 README 的工作树。各项目的原始实验与截图随源码保存，独立评审报告提供额外的反例和非默认条件。

## 结果适用范围

- P01–P04 的结论分别受二维平衡晶形、交叉评分面板、标量轴上光学与封闭等努力捕获模型的假设约束。P02 为样本点估计。P03 比较了两种数值传播模型。P04 报告支持范围及远尾判断。
- P05 的木芯余量是几何与木材系数的计算工票。P08 的拼印页和 P11 的针样验证包括文件尺寸、渲染和交互。实木跨季变化、实体打印和上枕效果仍需实物条件。
- P10 交付原创无声短片、工程和可解码导出。移动流程在窄屏 Chromium 及模拟触控下实测。P12 的 GABC 交换覆盖 README 明示的子集，已实际编译到 GregorioTeX 指令。
- P14 模拟顺序写分区设备。P15 证书适用于给定点集和圆心范围；测头误差、滤波与机械误差不在其数值证书中。P16 证书核验使用指定的同步电路模型。
