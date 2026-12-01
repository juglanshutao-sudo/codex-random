# Lens Contact · 景深随身卡

风景摄影师可以根据最终照片的印幅和观看距离，选择刚好覆盖前后景的最大光圈。输出是一张 210 × 148 mm 的 PDF，包含每档光圈的近界、远界、超焦距、倒距离刻度图，以及可实际量取的皮腔伸长尺。相机旁无需电子设备。

[打开示例 PDF](evidence/valley.pdf) · [示例数据](evidence/valley.json) · [需求与技术参照](RESEARCH.md) · [验证记录](STAGES.md)

![150 mm 皮腔镜头在 8 米对焦时的景深卡](evidence/valley.png)

## 做一张自己的卡

需要 Python 3.10+ 和 ReportLab 4。建议使用虚拟环境。离线使用已安装的依赖即可。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python focus.py examples/valley.json --pdf valley-card.pdf > valley-report.json
python -m unittest -v
```

复制并修改 [valley.json](examples/valley.json)。长度都带单位，支持 mm、cm、m、in、ft，可混用。焦距填镜头的实际焦距。capture_width 是成品所用底片或传感器区域的宽度，print_width 是它在画面上对应的宽度，裁切、留白时请用实际成像部分。viewing_distance 为眼至照片距离。acuity_arcmin 是人为设定的可接受模糊斑**直径**视角，以角分计。focus 为设定物距，subject_near、subject_far 给出需要覆盖的景物范围。物距从前主平面量起，focus、subject_far 可填字符串 inf。stops 写入镜头实际可用的 1–8 档，distance_unit 决定卡片上的物距单位。

示例用 150 mm 镜头、120 mm 宽成像、16 英寸输出、45 cm 观看距离、1.5 角分容许角。焦点设在 8 m 时，f/16 覆盖 6.044–11.83 m，离目标 6–12 m 差一点。f/22 覆盖 5.536–14.41 m，是给定档位中通光孔径最大的可选档。若所有档位都不能覆盖，卡面显示 None。图中的短竖线是需求边界，条形两端是计算边界。INF 表示无穷远。表格距离为四位有效数字，选择光圈使用未舍入的边界。

按实际尺寸、100% 打印，关闭适配页面。A4、Letter 等大纸也可按实际尺寸打印这张小卡，确认横尺 0 与 50 两刻度中心相距 50 mm。以整组平移对焦的对称薄透镜为模型，从无穷远位置往外伸出示例的 2.866 mm 即为设定焦点。短红线标记 50 mm 以内的行程。内对焦镜头使用物距表；实镜的主平面、瞳倍率和对焦刻度会引入差异。

## 光学模型

设焦距 f，设定物距 s，光圈数 N，观看距离 V，容许角直径 a（弧度）。放大率 E = 成品宽 / 实际取景宽，传感器模糊直径 c = 2 V tan(a/2) / E，若以半径表示则为 c/2。令 K = f²/(Nc)，H = K+f。有限焦点下，近界为 Ks/(K+s−f)，s<H 时远界为 Ks/(H−s)，s≥H 时远界为无穷。无穷远对焦时近界为 K。由透镜共轭，整组镜头相对无穷远的额外伸长量为 f²/(s−f)。单色几何模型假设平行像面、无移轴倾斜，忽略衍射、镜头像差、运动和感光介质的分辨率。实拍景深边缘是渐变的。

数值结果以 mm 写入标准 JSON，可复核每档的原始界限与覆盖判断。无穷远编码为字符串 inf，无法覆盖时推荐光圈值为 null。超焦距等边界附近优先读取完整数值。

## 项目

项目号 20261201-c79237b0b4-P16，负责人 /root/p16。入口为 focus.py，optics.py 负责打印条件和光线几何，card.py 生成校准卡。验收包括共轭光线复算、无穷远两侧的边界测试、命令行生成可打印样本、页面与 50 mm 尺的独立测量。未进行物理打印或相机实测。

代码按 [MIT](LICENSE) 发布。PDF 的内嵌 Bitstream Vera 子集采用随 ReportLab 分发的[字体许可](FONT-LICENSE.txt)。
