# Curl Allowance · 潮池的三枝

为衍纸课设计有限原料的材料包。先把同批次、同放卷手法的样卷读数换算为裁长区间，再按各件最高用量配条。打开 [五页 A4 印样](demo/kit.pdf) 可直接查看定位图、裁长表、标定及原料坐标。[定位图预览](evidence/placement.png) · [示例项目](examples/tidal-garden.json)

本例的绿、朱、金三批纸厚、芯径和四组样卷读数均为 **2026-12-03 构造的模拟量测**。没有实体卷样或纸面打印实测。使用自己的纸时，请替换批次、量测范围、记录日期及出处。

## 从样例开始

需要 Python 3.10 或更新版本。检查与修改项目只使用标准库。导出、复开与完整自检需 PyMuPDF；已验证 Python 3.12.14、PyMuPDF 1.26.6。可用已备好的 wheel 在无网教室安装。生成验收缩略图另需 Pillow，正常出包无需 Pillow。

```sh
python -m pip install PyMuPDF==1.26.6
# 已备本地 wheel 时
# python -m pip install --no-index --find-links /path/to/wheels PyMuPDF==1.26.6

python curl.py new my-class.json
python curl.py check my-class.json
python curl.py set my-class.json /parts/15/release '[9,9.2]' my-class-edited.json
python curl.py export my-class-edited.json class-kit
python curl.py reopen class-kit
```

这一处修改将金色 O4 的预裁长从 79 mm 改为 102 mm。打开 `class-kit/kit.pdf`，打印选 A4 / 实际大小 / 100%，关闭缩放适配。量尺检查首张标出的 50 mm，再按裁图上列出的毫米坐标量切。裁图的比例条各自归一到原料全长。PDF 及 SVG 可离线打开。两份定位图均为 A4，SVG 根节点以 210 mm × 297 mm 指定自然打印尺寸。复开时还会在两份成品中分别读取 50 mm 校尺的实际向量长度与位置。V1 旧 SVG 可使用同包 score.json 重新导出。将 `class-kit/score.json` 复制出来即可接着创作，`set` 与 `export` 均使用新的目标名称。

| 输出 | 用法 |
|---|---|
| `score.json`、`placement.svg` | 完整保存作品、纸批、来源、原料和曲线；SVG 是向量定位底图 |
| `kit.pdf` | A4 原尺寸定位图、每件区间与预裁长、分组标定、逐根原料切分顺序 |
| `materials.csv`、`cuts.csv` | 教师备料、表格筛选；在切图中以“套号.件号”识别每个实体单件 |
| `plan.json`、`manifest.json` | 求解详情、搜索预算、六个导出文件的 SHA-256，可重新计算比对 |

## 录入自己的纸和图

1. 纸批用独立的 `id`。同色但厚度、宽度或生产批次不同的纸分开录入。在 `batches` 内填写颜色、宽度、厚度上下界、卷针芯径；在 `measurement` 内填写来源、日期及 `origin`。厚度以多张叠测总厚除以张数，保留读数误差或重复测量范围。模型将芯径作为给定常量。
2. 为每种释放方法录入同批样卷。量好纸条有效长度，在同一卷针上成卷，用相同的放松方法读取捏形前外径；以 `length` 和 `release` 的上下界输入。样本纸长包括参与卷绕的纸，不含另备的接缝或直尾。闭口圆、眼形和水滴共用 `loose` 组；单端无尾的开口卷使用单独的 `open` 组。各组保存 `date`、`source` 和 `origin`，自己的实测写 `measured`。换操作人或湿度时可另立一批并重新制样。
3. 没有样卷时，参照 [未标定示例](examples/uncalibrated.json) 显式给出 `samples: []`、`assumed_fill: [低,高]` 与 `origin: "assumed"`。样本缺失且没有假设时会报错。目标直径跨出组内观测跨度会标为“外推”；组内跨度只是所录读数的外包。
4. 修改 `parts` 添加或移动卷件。每件有独立的 `id`，`batch` 指定色批，`shape` 可选 `round` 松圆、`tight` 紧圆、`marquise` 眼形、`teardrop` 水滴、`scroll` 开口卷。`release` 给出卷起/释放后的直径区间，`glue_mm` 为接缝预留。成形后的目标定位宽高 `w,h` 独立填写，程序不预测捏形后的轮廓。
5. 所有长度均以毫米计。画框坐标 176 × 160，原点在框左上；`x,y` 为轮廓中心，`angle` 为顺时针度数，`label_dx, label_dy` 为编号偏移。`stems` 可输入三次贝塞尔线段，每行依次是起点、两个控制点和终点的 x/y。这些线印在底纸上。修改图后打开导出页检查遮挡。
6. 原料 `stocks` 按每根分别录入 `id, batch, length_mm`。全局 `kits` 是要实际打包的套数，`kerf_mm` 为每件切损，`trim_each_mm` 为使用一根时左右两端各自修边量，`reusable_mm` 为可回收余条的最低长度。工具接受整数毫米的原料、修边及切损。每批求可行分配，可在最大件优先后回溯改派。未启用原条完整保留。同色不同批不混配，部件不拼接。输出首个完整可行分配，未优化最低开条数或售价。

举例：J01 长 430 mm，两端修边各 2 mm。J1 的裁段为 2→206，预裁 204，随后损 1；J3 的裁段为 207→411，随后损 1；到右修边起点 428，剩余 16 mm。该段低于 50 mm 回收门槛，记为碎余。

## 区间与不可行见证

设芯径 d、释放/成卷外径 D、纸厚 t，环形面积 A(D)=π(D²−d²)/4。理想紧卷取填充率 1，纸长为 A/t。每个松卷样本提供有效长度区间 [L₋,L₊] 与外径区间 [D₋,D₊]，其填充率范围为 [L₋t₋/A(D₊), L₊t₊/A(D₋)]。取同批同组所有下界的最小值 f₋、所有上界的最大值 f₊。对目标外径区间再传播，预计裁长范围为 [f₋A(D₋)/t₊ + g, f₊A(D₊)/t₋ + g]，g 为接缝留量。预裁取上界向上整毫米，另计每件切损。样本和目标厚度按独立端点传播，可能偏宽；现场试卷后可逐次修短。

默认套件的 16 件分入 7 根原料，另有 4 根完整保留。绿色、朱色、金色分别用掉 3、3、1 根。[默认分配记录](demo/plan.json)

| 可运行案例 | 实际结果 |
|---|---|
| `python curl.py check examples/short-stock.json` | 朱色留下 1 根原料，可用 426 mm，上界含损需求 1035 mm |
| `python curl.py check examples/uncalibrated.json` | 朱色设为假设区间后，5 件各需至少 240 mm（含切损），4 根原料只能各容纳 1 件 |
| `python curl.py check examples/tidal-garden.json --limit 1` | 达到搜索预算，返回“搜索未决”，可以提高预算重算 |
| `python v0_check.py` | 理想紧卷为 120π；两根 10 可恰放 6、5、3、2、2、2；另案三件 6 无法放入两根 10 |

每批先检验最长单件、总量和给定长度门槛所需的件数，再按剩余长度对称性去重并完全搜索。搜索完仍无解会记录状态数。同一份项目及预算可重算搜索。退出码 0 表示完整可排，2 为无效输入、依赖或读写错误，3 为上界方案不可行，4 为搜索预算用完且无已证不可行批次。多批混合时每批独立标注。失败方案同样可导出，PDF 会显示相应纸批的见证。物理用量可能落在低端，区间上沿不可排只针对该保守备料要求。总单件数上限 240、原料上限 200，每批默认 100000 个搜索状态。

## 独立试卷：验证修短后的实际用量

备课前先导出一份预测。用同批同组纸另做若干试件，保留每次试卷的操作者、日期、来源、纸批、实际取用的纸条长度和最后剪掉的总量。若需换取更长的单根纸，填入该根的实际起始长度。纸条最终用量含粘接端；试卷在与标定相同的放卷阶段读直径。单批次预测和试卷记录各自保留来源类型，控制台与报告均可区分。

```sh
python curl.py trial-sheet demo class-trials.json
# 编辑 class-trials.json 的来源、操作者及实际试卷读数，然后保存
python curl.py trial-report demo class-trials.json class-trial-report.json

# 跑已填好的模拟课堂例，不需手动录入
python curl.py trial-report demo examples/trial-session.json simulated-report.json
```

`trial-sheet` 从已保存的预测生成 16 行待填记录，并绑定项目与预测文件的 SHA-256。一次记录对应一个操作者和一次量测来源，`origin` 填 `measured` 或 `simulated`，`source`、`operator`、`date` 必填。各次试件的 `id` 唯一，也可复制一行并改编号来重复试卷。每行 `part` 对应原部件，`blank_mm` 预填课程预裁长，实际另取长度时请修改；`trim_mm` 填修短总长，`release_mm` 填捏形前实读直径。两条读数均留空时记为待测，只填一条将报错。

只有达到原目标直径的独立试件参与区间命中统计。报告逐件保存两端预测值、预裁量、最终用量和超预裁量，并按纸批汇总。课程样例的 7 条教学模拟记录中，5 件直径达标，其中 2 件落于区间，1 件低于下界，2 件高于上界；另有 1 件直径偏离、1 件待测。朱色 V1 在达标时用 216 mm，超原预裁 10 mm。金色 O4 用 79 mm，略高于连续区间上端，仍在整毫米预裁额内。试卷数据不会回填原标定或改写生产切图。若据此修改标定，应另存后重新出包、使用新的独立试件验证。

这批模拟读数专为覆盖各结果而构造，没有估计真实覆盖率或课室节材率。另应记录并自行判断胶合、成形美观及湿度变化。[模拟试卷表](examples/trial-session.json) · [逐件报告](evidence/v3/trial-report.json) · [实际 CLI 与三色守恒核对](evidence/v3/cli.txt)

## 需求、参照与差距

| 真实参照 | 据此作出的设计与已知差距 |
|---|---|
| [The Quilling Guild 术语表](https://quilling-guild.weebly.com/uploads/1/3/5/9/13590118/techniques_and_terminology_chart_from_the_quilling_guild_april_2015_version.pdf) | 闭口松卷、泪滴、眼形、开口卷和紧卷有独立名称。本工具支持其中五类，未实现双卷、梳编和立体卷。 |
| [Crafting Communities 手作教程](https://www.craftingcommunities.net/paperquillingtutorial) | 可操作课程包括卷绕、造形和粘贴，历史材料包可附预裁彩条。教师需自己提供操作手法、批次量测及试卷判断。 |
| [Made Good Designs 课堂用图样与切条工具](https://madegooddesigns.com/tools/quilling-patterns/) | 教室/社团用编号定位图、按颜色长度计件以及打印裁条图有公开工作流。该工具已有裁图、纸厚输入及按条长计算张数。本项目增加分批松卷量测包络、逐根异长原料、不可行见证和保存复算；现有套件仅一份原创图，未做课堂节材对照。 |

上述三份资料在 2026-12-03 再次打开核对。参考只用于需求与术语；场景、布局、茎线、卷纹与造型坐标都是项目原创。与相关紧卷定长量规相比，本项目的主要输入是放卷样本和有限原料，输出是带依据的裁长范围及具体配条。

## 复核、使用范围与授权

```sh
python v0_check.py
python selfcheck.py
python evidence/run.py
python evidence/trial-replay.py
# 重生成审图用 PNG 另需 Pillow
python evidence/render.py
```

[真实操作记录](evidence/cli-run.txt) 含编辑、导出、复开、错误码与打印校尺向量复核。[V1 自动检查](evidence/test-run.txt) 包括 180 个小实例与独立笛卡尔枚举的对照、跨批、双套守恒、改动档案检测。[四种版面试排](evidence/four-directions.png) · [实际页面缩略图](evidence/all-pages.png) · [V0 条件](versions/V0.md) · [V1 交付记录](versions/V1.md) · [V2 双格式实尺](versions/V2.md) · [V3 留出试卷与证据](versions/V3.md)

数值检验限于软件、合成样本与离散排料；湿度、捏形手法、纸条纤维、实体打印比例和胶水对成形的影响尚待实物试制。此版本以命令和固定 A4 印样交付，未设计窄屏交互。图样可由教师复制修改。[创作与依赖授权](LICENSES.md)
