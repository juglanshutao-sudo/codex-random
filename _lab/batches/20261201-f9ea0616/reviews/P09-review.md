# P09 书口阶梯画 · 独立审查

评审为 /root/p10，未编辑 P09 产品。2026-12-02 在 Linux 与 Python 3.12.14 上检查。先取两张实际 PDF 栅格页，只知道目标是比对闭合/展开及在工作台辨认逐叶色带；随后才打开代码和设计说明。

## 盲看与修正

初稿第一张的闭合金纹与展开灯塔易区分，但字体间距断裂，标题和小字中英文单词出现错位。第二张能找到叶号和左右方向，然而小小的 F、T 要来回对照顶部图例，切面色带在整页预览几乎看不见。向作者反馈字体、逐带全称和图例问题。作者嵌入字体，改为 FACE/TIP 并加入明确标为仅检查的放大图。实际重新打开两张终稿。字体间距恢复，001–006、HEAD、TAIL、尺和原尺寸条可读，右侧的放大图与实际转印行可分清。盲审 PNG 保存在项目 evidence/v1/，复验为 evidence/plate-01.png 和 plate-02.png。

## 独立操作

- 另造三叶、100 mm 长、1 mm 厚的双彩图。每叶用不同纯色，首尾各半互换红蓝通道。实际运行 make，删除源图，再分别重开 0°、45°。得到 1000×30、1000×42 两张图。逐叶检查头尾两个 x 坐标，合拢为切面颜色，斜面上一个台阶先是正面色、再是切面色。样本具有不对称方向，检查可捕获翻转和倒序。
- 用 PyMuPDF 打开生成 PDF，测得 A4 为 297×210 mm，生产页出现六个 100.000×1.000 mm 真尺寸图块和六个 72×4.5 mm 检查图块。每叶两个实际图块对应 FACE/TIP。
- 用公开 CLI 对示例校准，整叠厚 15.84 mm、首末尖错距 40 mm、两读数各自 ±0.5 mm。独立计算每种情形的角度和投影像素高。五个输出 PNG 均打开，五角依次为 68.669355、69.045128、69.519098、67.808202、68.304704 度；中心切面占比 13.23137%，投影总高 43.546451 mm。
- V2 损坏输入反例：将图集 geometry.json 的 length_mm 置零后，proof 抛出 ZeroDivisionError。报告后作者加入口检查；终稿相同输入退出 2，诊断为 invalid patch geometry: length_mm。终稿的三项自带测试亦全部通过，包括错误输入、0°/混色几何及校准角点。
- 根据 README 核对规模、字体、依赖、运行步骤、来源及产品清单；本次验证是屏幕和 PDF 数字几何。实体印刷、颜料、纸张及夹具误差需生产者测量，现有报告也作此限定。

可复验命令（在项目目录）：

```sh
python3 -B verify.py
python3 -B edge.py make samples/gilt.ppm samples/beacon.ppm /tmp/new-reveal
python3 -B edge.py proof /tmp/new-reveal /tmp/new-angle.png --fan 45
python3 -B edge.py calibrate demo /tmp/new-cal --block-mm 15.84 --run-mm 40 --error-mm .5
```

V3 最终核对的 SHA-256。edge.py 为 b47482a9f2e6e78e7d11f811024a0131aa20fa6d94986d4932de3b46623867fd，proof.py 为 b8d2716279f6f5fe4a6509c4d4a353b6712fb50ae3cbbe4ee4c02aa311e19e6d，plates.py 为 85d6c90b381a27885576e613e3bb4b185d2c9b2665c2012738af0a75b4ec3035，verify.py 为 885e459444e876164a7976abfbe562aad93b807f3975dbbba34d84fe2a62b4b9。两张复验实际印版分别为 4fda5164cab3c74b4d2f786c42ff30f573f1773510212f3b32d1be6ecad97271 与 8361468e4ddf656412a573640d4ddfeefa76cd5f4fa8a706b4c0f20147d757a5。独立评审接受数字图集、读回与制版范围。
