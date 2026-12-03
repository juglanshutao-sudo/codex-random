# 线盘余量簿 · 立项手记

单挤出机 FDM 打印者拿到切好的文本文件，又有一卷称过净重的余料。目标是开工前判断材料够不够，并定位余量第一次被哪行指令超过。文件中的用量占位符可能从未填入。可观察指标是一次命令得到结论、差额和源行，可用逐行表复核，全程离线。

## 参照与需求核对

2026-12-02 UTC 实际查阅下列来源。前两项查看公开帮助/界面说明；未做硬件试打或外部软件交互测评。

|参照|实际查看范围与已具备的能力|本工具的取舍|
|---|---|---|
|[PrusaSlicer G-code Viewer](https://help.prusa3d.com/article/prusaslicer-g-code-viewer_193152)|阅读 Features、输入、注解兼容性。可打开其他切片器的文件，滑动查看分层路径和时间。|用户已有切片文件，只需要称重余量与 E 轨迹，省去逐层拖动。|
|[FLXCode G-code Viewer](https://flxcode.com/gcode-viewer/)|核对页面上的 Filament weight、材质/线径、What it reads、限制；网页提供本地层预览、长度、重量和回抽计数。|保留自定义密度、首个不足行，以及分清回补和新料的逐行账本。|
|[Marlin M82](https://marlinfw.org/docs/gcode/M082.html)、[M83](https://marlinfw.org/docs/gcode/M083.html)、[G92](https://marlinfw.org/docs/gcode/G092.html)|核对 Description、Notes 和 Parameters。G90/G91 会清除 E 模式覆盖；G92 E 赋坐标。|坐标、回抽欠量、累计新料分别保存；标明面向这套 Marlin 语义。|
|[Prusa OpenPrintTag](https://help.prusa3d.com/article/prusa-openprinttag-upgrade-for-core-one-l_1246289)、[EasyPrint](https://help.prusa3d.com/article/easyprint_898029)|读实际余量可称重复核以及切片后显示用料克数和米数的流程。|当前替代流程是称净重、查切片器克数再手算。对上游 OctoPrint 用例，头部留有 #F_WGHT#，直接读取摘要得不到克数。称重与材料参数仍需用户提供。|

## 承诺与失败条件

V0 先用带部分回补的手算序列检验“所有正 E 增量都是新料”的基线。预期正增量 21 mm，实际越过既有供料边界仅 14 mm。若两者相同或状态机并非 14 mm，暂缓实际文件分析。
V1 支持明确列举的文本指令，报告累计新料、分层、首次缺料行与可选 CSV。验收包括等价绝对/相对输入，G92 发生在回抽欠量中，混合全局/局部模式，余量恰等、略小和不支持的模式。真实文件需要独立长度核算；用不同的最大前进位置模型比较。

难点是区分计数器归零与物理回撤、兼容有空行/注释的真实文件、保留不足行的准确性。按被拉出供料边界的最大长度建模，终末退丝保留欠量；忽略温度、输送打滑与框外装卸。参数缺失的宏、多挤出机、固件回抽和体积模式应给行号诊断。先保持 Python 标准库离线 CLI，分层以显式切片器注解为准。
