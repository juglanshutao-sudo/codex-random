# 双面家书

一张只有两种纱色、可以从两边作画的织样明信片。原创样本「潮汐归舟」用错开的船帆和两行浪纹演示一条共同边界。正面每换一个图格，反面镜像位置就显出另一种纱。可以在反面标出希望保留的纱色，逐格核对两面的愿望能否同时织成。

## 打开与创作

在本目录运行以下命令，在浏览器打开 <http://127.0.0.1:8049/>。应用使用原生 HTML、CSS 和 JavaScript，运行只需浏览器与一个静态文件服务器，页面不会下载第三方资源。

```sh
python3 -m http.server 8049 --bind 127.0.0.1
```

1. 选 A 纱或 B 纱，在任一面点格或拖画。两面均沿竖边翻读。点「放大单面」可以在窄屏上编辑。键盘可用 Tab 进入布面，用方向键选格，空格或回车落笔。
2. 在「落笔方式」选择「标定反面期望」，选纱色并点反面。白点代表织样已经满足期望，红叉及坐标表列出冲突。改回「换层绘图」即可调整实际织稿。擦除模式只移走期望。撤销保留最近 60 次操作，同一笔拖画算一次。
3. 拖动「图行」，检查四纬的交织点；展开编号可直接查看手挑经号。图行 01 在底边，列号从各面自己左侧起算。两把梭子的左右按正面计。
4. 「保存作品」下载 JSON；「打开作品」导入它。浏览器也会尽可能恢复同来源的上次草稿。正式交接应保留下载文件。无效导入保留现有作品。
5. 双面 SVG 适合放大或印成卡片。提挑 CSV 同时包含梭色、走向、经号、综组和全部 48 个升降位。穿综 CSV 逐根写明经号、颜色和综组。打印工作纸为四页 A4，含双面卡、完整 48 纬和可剪裁 3×3 纸带练习。纸带按 100% 缩放，检查 50 mm 校准线。

可直接打开 [互动操作生成的作品](demo/homecoming.foldback.json)、[双面织样](demo/postcard.svg)、[逐纬提挑 CSV](demo/lift-plan.csv)、[穿综 CSV](demo/threading.csv) 和 [四页打印册](demo/weaving-workbook.pdf)。「远星」版本在归舟的右上方加了一颗星。

## 交织规则与范围

每图格 4 经 × 4 纬。经按 A、B、A、B 排列，分别对应每层第一、第二根经线。纬按 A→、B→、A←、B← 进纬。相同颜色的经纬用交错的两个平纹相位结合。颜色不同的交点，表层所属纱在线的上方。每一列经线随 48 次进纬形成升降序列，序列完全相同者合入同一综组。逐根提挑清单适合手动选经；按综组操作需要具备相应独立控制能力的设备。

固定 12×12 图格与竖边翻面。A、B 两个数字层各有自己的经和纬；织样图是层序与平纹的示意。未完成纸条实穿、织机试织或成品拍摄。压实、组织边缘、接纬、纱线摩擦与洗后收缩尚无实物数据。纸带样为当前图案左下角的截取，演示表中的交织顺序。

## 需求与三份参照

本批 D 类个人创作命题面向第一次学习双层组织的人。具体设计目标来自任务的双面明信片与可回算织稿说明。以下三个参照支持工艺和计算选择，没有使用其中的图片或艺术设计。

- Madelyn van der Hoogt 的答疑区分结构单元和图案单元，要求图案手挑与背景手挑配对，每层下次进纬的平纹提口相反。本作固定每层 2 经 2 纬，并校验每个交点。文章允许多种结构尺寸，当前作品只实现一种。[Handwoven, Doubleweave Pick-Up](https://handwovenmagazine.com/doubleweave-pick-up/)
- Jane Patrick 的 Schacht Flip 操作说明列两把梭子、上下层相换所需挑杆与综片位置。本作将梭子分色并标左右走向；输出为独立选经表，无法替代该机器的实际穿综、挑杆与手势说明。[Schacht, Doubleweave on the Flip Loom](https://schachtspindle.com/blogs/archives/doubleweave-on-the-schacht-flip-loom)
- Ralph Griswold 的原文第 1–2 页用二值矩阵表示经浮纬沉，通过区分列求综数、分配穿综。这里直接比较完整列并从穿综和提综表还原原矩阵。本文另产踏板与系综，而本作输出独立提综与手挑清单。[From Drawdown to Draft, PDF](https://www2.cs.arizona.edu/patterns/weaving/webdocs/gre_fa.pdf)

## 复验

Node.js 18+ 可运行组织检查；浏览器操作重放需要 Python 3、Playwright 与可启动的 Chromium。可用 `--browser` 指定 Chromium 路径。重放仅在回环地址提供本项目文件。若在限制浏览器启动的沙箱中，需允许回环套接字。命令可从仓库任意副本运行。

```sh
node scripts/v0.cjs
node scripts/model-check.cjs
python3 scripts/replay.py --out /tmp/foldback-replay
pdfinfo /tmp/foldback-replay/demo/weaving-workbook.pdf
```

V0 穷举 512 种 3×3 图形并注入一处错误；V1 另外检查空白、全深、中央交换、阶梯、字母 F、偏心窗和原创船图。重放从公开页面点画、标定、撤销、修复冲突、翻面、导出，清空后重新打开，再从两张 CSV 回算 2304 个交叉点。具体输入、结果与成品存放在 [evidence](evidence/) 和 [demo](demo/)。设计与阶段边界见 [DESIGN.md](DESIGN.md) 和 [ITERATIONS.md](ITERATIONS.md)。

源代码与原创图样采用 [MIT 许可](LICENSE)。工具包括 Node.js、Python 标准库、Playwright、Chromium 与 Poppler。使用系统中文字体；交付文件不附带字体。
