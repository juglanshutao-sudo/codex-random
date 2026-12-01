# 选题与参照

2026-12-01 UTC 查阅。目标读者是给课堂制作触觉线图的教师或转录员。APH 的 TactileView 手册第 4.01、4.04 节说明了从空白画布绘制、结合多个工具、从复杂图像中挑出关键轮廓的实际流程。教师访谈研究 *Tactile Materials in Practice* 记录了教师定制、获取和使用触觉材料的经验，研究提出应支持快速原型制作。由此推断，能编辑少量坐标、重排纸张并复核每个点的工具，可帮助教师反复做同一张练习图的变体。尚未招募教师使用本软件，也未测量教学成效或节省时间。[研究原文](https://arxiv.org/abs/2202.12280) · [TactileView 手册](https://www.aph.org/app/uploads/2025/04/TactileView-manual-2024.pdf)

| 查阅的参照与媒介 | 本项目对照的能力 | 已验证范围与差距 |
| --- | --- | --- |
| TactileView 软件手册，§4.01、4.04，纸张设置章节 | 可从空白开始画示意图，改变纸张时保留坐标 | 原创双汊河图包含路径、圆、框和观测点，可改动源文本和重新出片。其图库、真实机器配置与盲文文本翻译均超出本项目范围。[手册](https://www.aph.org/app/uploads/2025/04/TactileView-manual-2024.pdf) |
| MTM 主持的 PEF 1.0 文档，规范、六点测试图示例说明 | PEF 物理页尺寸、单面、必填题录、空单元、点位无损 | 实际按全部六点组合试探，由独立读取程序打开输出。导出器生成一个卷、一个章节及等尺寸的物理页。[规范](https://braillespecs.github.io/pef/pef-specification.html) |
| DAISY Pipeline，HTML to braille 操作文档的纸宽、PEF 和校样设置 | 已分页中间文件与供编辑查看的校样可以并存 | 一次命令得到 PEF、Unicode 整图与逐页定位表，重开比对；下游须配置适合压印机的驱动或转换器。未运行 Pipeline。[说明](https://daisy.github.io/pipeline/Get-Help/User-Guide/Scripts/html-to-pef/) |
| Unicode Braille Patterns 官方字符表 | 六个点号与位置独立复核 | 读取端用 Python 所带 Unicode 名称逐点还原，对六个独立点位做人工编码断言。[字符表](https://www.unicode.org/charts/PDF/U2800.pdf) |

重点风险是错置点（尤其误用八点单元第四行）与横、纵拼缝丢失。失败标准为测试真值中任一点消失、镜像、进入空边，或者物理页不能按拼版序还原校样。承诺从可改写的原始配方开始，完成本地出片、拼版定位和重新读取。验证单面数字页的内容；接触纸张时的质量另需压印机及读者现场检查。
