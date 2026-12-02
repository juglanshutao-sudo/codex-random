# 掩模交件单 · Segment Delivery

把 COCO 全景训练或验证标注的 JSON 与 RGB PNG 放在一起核账。每一行给出图号、段号、原始类别、宣告及实测面积、外接框和可回查的首个像素。遇到坏标注会继续查后面的图。可在标注导出之后、导入训练框架之前运行。

## 三分钟试用

需 Python 3.10+、Pillow 10+。在项目目录执行：

```sh
python -m pip install -r requirements.txt
python audit.py examples/official/annotations.json examples/official/masks --inventory > official.csv
python audit.py examples/hand/broken.json examples/hand/masks > corrections.csv
```

第一条核查命令读取 COCO Consortium 的两张真实标注图，产生 50 个真实分段行与 2 个 void 行，退出码 0。第二条应返回 1。打开 corrections.csv，图 10 中的段 257 声明为 2 像素，实测 3 像素，框从声明的 `[1,0,1,2]` 扩到 `[1,0,2,2]`，类别 99 也没有定义。段 65537 只出现在图中，图 10 的证据坐标为 (3, 2)。图 11 重用同一段号并单独通过核对。[正常输出](evidence/official.csv) · [负例报告](evidence/hand-broken.csv) · [数据署名及版本](examples/SOURCES.md)

### 核查自己的标注

```sh
python audit.py annotations/myset.json annotations/myset > audit.csv
```

- 段号为 `R + 256 × G + 65536 × B`。以图内 ID 汇总所有同色像素，形状可以不连通。全黑为 void；为它保留面积行，若 JSON 将它声明为实际段则报告 `declared_void`。
- `pixel_bbox` 与 `declared_bbox` 均为 `[左, 上, 宽, 高]`，坐标按原图从零计数，边界像素计入宽高。`witness_x/y` 是按行优先扫描的首个真实像素，缺像素时这两栏为空。
- `png_only` 对应需要补 ID 声明或重新导出的像素，`json_only` 用于查找遗漏的掩模段。`area_mismatch`、`bbox_mismatch` 可对照同一行的双份数值。状态可并存，使用竖线分隔。
- 缺图、未知类别、重复 ID、图像尺寸不符等错误也会形成可筛选行。默认只查清单中列出的图，传入 `--inventory` 会递归列出根目录内清单未引用的 PNG。把子集 JSON 与混合目录搭配使用时，按实际要交付的范围选择此开关。
- 标准输出是 UTF-8 CSV，标准错误是检查摘要。退出码 0 表示所选检查通过，1 表示有交件差异，2 表示输入、命令参数或报告输出错误。退出 2 时丢弃可能只写出一部分的 CSV。

仅支持 8 位三通道真彩单帧 PNG 和含 `images`、`annotations`、`categories` 的标注文件，段必须携带 `area`、`bbox`、`iscrowd`。依赖文件不能越过掩模根目录。调色板、缩放后的颜色近似值、训练标签索引、预测提交和质量评分 PQ 不在核查范围。若像素与 JSON 同时以相同方式标错，此工具无法验证语义。原始标注和照片不会被修改。

## 复核

```sh
python evidence/v0_probe.py
python -m unittest discover -s tests -v
```

先导用与主路径不同的颜色直方图复算两张官方图的段号和面积。测试另含手工坐标清单、随机像素点集的独立面积/框/见证比较与不可读文件。实现原创，Pillow 承担 PNG 解码；需求来源及三项参照在[立项记录](registration.md)。

批量交件时使用 `--image-summary`。每幅图一行汇总实际扫描的像素数、void 面积、异常明细行数、每类异常计数及首个有像素可核查的段号和坐标。可先按 issue_rows 筛图，再用默认明细对账。没有像素的清单错误或额外文件也保留。官方两图的 52 行明细缩为 2 行，覆盖原有 503,680 像素；手绘坏例保留四个异常明细行的计数。[真实两图摘要](evidence/official-images.csv) · [负例摘要](evidence/broken-images.csv)

**V2** 拒绝有重复字段的 JSON，按实际交付文件名清点额外 PNG，并在成功摘要前检查 CSV 刷写结果。修复前 3 项定向测试全部失败，修正后 8 项测试通过。[复验](evidence/v2-tests.txt)

**V3** 实现逐图交接摘要和可回查坐标，增加从明细核对摘要的 CLI 回归，共 9 项测试通过。[结果](evidence/v3-tests.txt)

## 交付与复验

[初评](docs/review.md) · [修正后的独立复验](docs/retest.md)
