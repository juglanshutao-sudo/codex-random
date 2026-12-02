# P14 独立体验评审 · V1

冻结提交 `c02e37f1396c4c0ac6a27fd580e1739a4a6f1522`。评审者 experience_review。

## 先看输出

盲审时逐张打开 `evidence/kingfisher-sheet.png`、`evidence/kingfisher-readback.png`、`evidence/nautilus-sheet.png` 和 `evidence/wide-sheet.png`。四张预览与后来冻结快照中的文件逐个核对，SHA-256 全部相同。

翠鸟纸样上画面倒卷成扇形，正中虚线圆旁有圆心和直径，短边标有 100% 印刷、20 毫米校验和看图方向。读回图中鸟喙朝右、脚站枝上、芦苇向上，前后对照明显。鹦鹉螺与鸟的纸样同框架，宽幅图伸近下边线。纸样字距异常，主标题像“M irror A nnu lus”，下方观察高度、距轴距离小且拥挤，缺画图标明量距点。仅这些数字图不能说明已实际打印并放镜验证。

## 独立操作与实现核查

- 用冻结版 `mirror.py` 重制一张不同参数的鹦鹉螺，A3 横向、125 dpi，半径 30 毫米、镜高 90 毫米、距轴 270 毫米、眼高 185 毫米。用 Poppler 栅格化纸样，另用 `verify.py` 从最终 PDF 回读镜像并目视检查。螺纹清晰，触手在右下方，画面未被裁走。纸面实测 419.99995×297.00000 mm，341620 个样点全部可见，PDF 回读可见区域的 RGB 平均绝对误差是 0.8373/255。新纸样的 Poppler 渲染标题连贯，原截图字距问题可能与栅格器有关。[新参数下的独立 PDF 回读](reviewer-readback.png)
- 用 42 毫米宽画框及 34 毫米瞄准高度重新生成宽幅翠鸟，独立 PDF 回读覆盖率为 97.7683%。逐张打开冻结样本 `evidence/nautilus/mirror.png`、`evidence/wide/mirror.png` 及 `evidence/wide/visibility.png`，宽幅画面顶中与底角的斜纹同掩码边界吻合。错误的源图指纹会被复核程序以 2 拒绝。9 项现有测试全部通过。
- **可复现的误验**　复制冻结的 `evidence/kingfisher/report.json` 到临时目录，以 PyMuPDF 新建同样 297×210 mm、单页全白的 `plate.pdf`，再执行 `python verify.py 临时目录 examples/kingfisher.png`。命令退出 0，几何可见率仍为 1.0，回读 PNG 完全空白，RGB 平均绝对误差已升至 175.9536/255。这会让依赖退出状态的印前检查放行错误的文件。[空白纸样的完整复核数据](reviewer-blank-result.json)
- 源码中 `verify.py` 检查源图指纹、页数与物理尺寸，计算并输出 PDF 指纹与像素误差。它没有核对生成时的 PDF 指纹，也没有用误差作结论。建议把成品 PDF 指纹随报告保存并在核验阶段比对；若保留只输出测量值的模式，应在界面中说明。纸面可另加眼、镜轴与纸面的侧视小图。本轮检查覆盖软件光路和 PDF 的物理尺寸，未进行实体印刷与镜筒观察。
