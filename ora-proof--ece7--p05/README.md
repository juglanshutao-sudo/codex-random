# 叠画验版 · ORA Proof

画师交接 OpenRaster 分层文件时，可以用本工具检查图层重新叠放后的画面是否符合文件自带的预览。它从每张图层 PNG 重建画布，输出合成图、差异位置图和含图层路径的 JSON。输入文件始终只读。

![原创港口示范的重建图，灯标已向右平移](evidence/shift/composite.png)

## 第一次使用

需要 Python 3.10+、Pillow 与 NumPy。下列命令均在本目录运行。已有依赖时可以离线运行。

```sh
python3 -m pip install -r requirements.txt
python3 ora_proof.py examples/harbor.ora harbor-check
python3 ora_proof.py examples/harbor-shift.ora shifted-check --probe 363,89
```

第一条验版命令应返回 0，标准样本的 144,000 个像素全部一致。第二条应返回 1，表示差异报告已成功写入。示例中编辑者把灯标右移 16 像素，归档内的预览仍显示旧位置。工具找到 146 个差异像素，边界为 `[356,82,387,97]`。边界采用左闭右开、上闭下开，原点在画布左上角。请给每次核对选择一个新的输出目录。

| 输出 | 怎样阅读 |
| --- | --- |
| `composite.png` | 从分层结构重新渲染的画面。 |
| `difference.png` | 橙色标出超过容差的像素。深色表示在容差内。 |
| `report.json` | 含画布、图层名、XML 序号路径、在画布内的范围、层级与模式。图层按绘制遇到顺序列出，路径编号保留 XML 的自顶向下顺序。 |

用 `--probe X,Y` 追踪一个位置。样本旧灯芯 `363,89` 的合成值为 `[95,89,93,255]`，归档预览为 `[255,244,195,255]`。探针列出覆盖该点的可见图层、层内坐标、源色与合成前后像素；隔离组的记录在组自己的透明缓冲中计算。再检查 `379,89` 可以看到移位后的灯标。覆盖一个像素的图层可能有多个，报告本身不能证明由谁、何时修改了哪一层。[示例诊断](evidence/shift/report.json) · [差异位置图](evidence/shift/difference.png)

## 判读结果

默认容差为 0。需要容纳不同软件的末位取整差异时可传 `--tolerance 1`。对每个像素，工具比较预乘 RGB 的三个 8 位通道和 alpha，取四者最大差。透明像素内部的 RGB 差异会计入字节级计数 `raw_different_pixels`，对可见差异计数 `visible_different_pixels` 和验版结论没有影响。报告会保留最大差值以及超过阈值的像素数。工具比较编码后的样本值。遇到 ICC、gamma 或色度块时会提示，屏幕校色、色域转换和线性光合成会影响其他软件的画面。

| 退出码 | 含义 |
| --- | --- |
| 0 | 与嵌入预览的差异在设定容差内。 |
| 1 | 有超出容差的像素，已生成诊断和差异图。 |
| 2 | 输入、参数、目标目录或支持范围出错，标准错误中有原因。 |
| 3 | 文件缺少 `mergedimage.png`。仍可打开重建图与图层报告。 |

## 支持范围

支持以 PNG 存储的栅格图层，样本深度最高 8 位；支持透明度、隐藏、正负位置、越界裁切、嵌套隔离组和直通组，以及 `svg:src-over`、`svg:multiply`、`svg:screen`。组合方式以 OpenRaster 0.0.6 为准。XML 中第一层在最上方。隔离组在透明图像上独立合成后整体应用组透明度，直通组将透明度乘到子对象上。有效 alpha 与每次合成结果采用 8 位取整。

没有版本号或旧版的平铺图层也可处理。旧版嵌套组须明确写出隔离方式。未实现的混合模式、特效、文本、SVG、动画 PNG、16 位输入或无法解释的图像/图层属性会报错，并指出不支持的内容。工具以一份作品为单位读取内存，单个画布或素材最多 1,600 万像素、所有图层合计最多 9,600 万像素。只从归档内读取相对路径；不解压输入到磁盘。

## 复现与来源

```sh
python3 examples/make_harbor.py
python3 evidence/v0.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 evidence/editor_check.py
```

最后一步可选，需要带 Python 批处理支持的 GIMP 3。示例作品《港口晨光》、两份 ORA、诊断程序和测试均为本项目原创。示范生成器以独立分层绘制步骤生成预览，不调用验版器。第三方 Pillow 使用 HPND 许可，NumPy 使用 BSD-3-Clause 许可，二者通过包管理器安装。GIMP 仅用于独立读回测试。

项目编号为 `20261201-ece7f16465-P05`，负责人为本批 P05。可查阅[需求与三个参照](evidence/research.md)、[迭代与验收记录](evidence/iterations.md)和[测试结果](evidence/tests.txt)。

对于 GIMP 另存的老式 ORA，如组缺少隔离属性，可用 `--legacy-groups isolate` 或 `--legacy-groups auto` 声明解释方式；默认保留拒绝歧义。报告会说明使用选择的每一个组，建议与原工具保存的预览核对。使用 `--probe-peak` 会自动选择最大差异中最靠上、再最靠左的像素，并按图层追踪。无需先目测猜选坐标。[逐层差异样本](evidence/peak.json)

[独立审查、受审版本与复现记录](REVIEW.md)
