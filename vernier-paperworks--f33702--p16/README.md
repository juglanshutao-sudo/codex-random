# Vernier Paperworks · 双尺纸工坊

从一张 A4 纸裁出主尺与副尺，移动副尺，记录哪些线看起来重合，再用编号反推位移。适合要在课堂上解释顺向、逆向和读数歧义的教师。预制练习用了放大的 5 mm 主尺节距，方便小组观察。

**直接打印** [裁切纸模 PDF](examples/print/kit.pdf)。看 [叠合答案图](examples/print/assembly.pdf) 或查 [逐线误差表](examples/print/marks.csv)。英语纸模中的 M 为主尺格号，J 为副尺格号。两者是索引，M 乘主尺节距才是毫米数。

## 用随附练习开课

1. 选择 A4、实际大小、100% 打印。用独立尺检查横 50 mm、竖 20 mm 的核对线。裁出两个虚线框，让有刻线的一边相接，零点对齐。
2. 运行以下命令模拟 J0 到 18.25 mm。容许偏差为闭区间 ±0.25 mm。J6 对 M9 的间隙是 +0.25 mm，J7 对 M10 的间隙是 −0.25 mm。恰好相等也计入。
3. 如果只记得 J7 和 M10，答案是 [18.25, 18.75] mm。如果两对线都看似重合，共同可行集是一个点 18.25 mm。删掉 M 后，同一个 J 每隔一个主尺节距就会再次对齐。

```sh
python3 -B vernier.py read examples/lesson.json
python3 -B vernier.py solve examples/lesson.json --mark 7:10
python3 -B vernier.py solve examples/lesson.json --mark 6:9 --mark 7:10
python3 -B vernier.py solve examples/lesson.json --mark 7 --window 15 25
```

生成新课例、改变位移、重新打开和复现如下。导出操作把本次输入写入包内的 session.json。相同的输入生成逐字节相同的文件。新建课例会保留已有文件，导出会核对已有包，内容不同须换输出目录。命令均从本项目目录运行。

```sh
python3 -B vernier.py new /tmp/vernier-retro.json --direction retrograde --pitch 5 --divisions 10 --travel-steps 18 --at 18.5
python3 -B vernier.py read /tmp/vernier-retro.json
python3 -B vernier.py export /tmp/vernier-retro.json --at 19 --out /tmp/vernier-19
python3 -B vernier.py export /tmp/vernier-19/session.json --out /tmp/vernier-19-copy
diff -qr /tmp/vernier-19 /tmp/vernier-19-copy
```

包中有两幅图，每幅提供 SVG 与 PDF，另有会话、全量读数 JSON 和 CSV 凭据。每条 J 记录最近的 M（并列全留），再列出容差内其他 M。每对线的有符号间隙是副尺线位置减主尺线位置。反算的 witnesses 给出每个观测单独允许的带，intervals_mm 给出所有观测同时成立的结果。分数记法保存精确值，如 73/4 即 18.25。

## 学理与边界

主尺节距为 p，副尺分 n 格，分辨步长为 p/n。顺向 J 从零点向右数，偏距为 j·p·(n−1)/n。逆向 J 从零点向左数，偏距为 −j·p·(n+1)/n。若记偏距为 v，主尺 M 的位置为 mp，则一对刻线给出的闭区间为 [mp−v−t, mp−v+t]，裁到 J0 行程和可选观察窗内。未知 M 对所有印出的主尺线取并集，多条共同观测取交集。空集表示这些观测互不相容。J0 和 Jn 在整格上可能同时吻合而指向同一读数。格距的一半附近还可能出现两个不同的容许读数。

支持主尺节距 0.5–20 mm，2–50 个副尺格，1–250 个主尺格的行程。完整含边界支持段的主尺须放入 165 mm。容差支持 0 到一个主尺节距。十进制或分数输入每部分最多 12 位。模型使用 Python Fraction。纸模可查几何，不提供实体设备的准确度、打印机实测或置信区间。

## 两张纸的缩放差会改变读数吗？

`calibrate` 从**有编号的吻合对**和印出的横向 50 mm 核对线，反算副尺零线相对于主尺零线的真实长度区间。若两尺来自同一张纸且假定横向均匀缩放，只需提供一次核对线实测长度。若来自分别打印的两张纸，则各测一次。`--gauge-error` 是各次核对线测量误差的绝对上界，`--tolerance` 是肉眼判为重合时允许的物理间距，两者单位均为毫米。20 mm 纵线用于检查输出方向与纵向比例，不参与水平方向的反演。模型未包含纸张局部伸缩、裁边偏斜或零线错位。

```sh
python3 -B vernier.py calibrate examples/lesson.json --mark 6:9 --mark 7:10 --main-gauge 50 --slider-gauge 50.5
python3 -B vernier.py calibrate examples/lesson.json --mark 6:9 --mark 7:10 --main-gauge 50 --gauge-error 0.1
python3 -B examples/print_study.py
```

第一条命令模拟主尺按 100%、副尺按 101% 输出。沿用 ±0.25 mm 的目测阈值，两对刻线一起约束出 [17.935, 17.98] mm。把副尺的核对线改为 49.5 mm 后，共同可行区间为空。第二条假定两尺共用同一倍率，输出 [18.213, 18.25] mm。若把两个 50 mm 核对线分开测并分别允许 ±0.1 mm，区间变为 [18.087, 18.277] mm。[顺逆游标的 16 组模拟结果](examples/print-study.csv)

设两张纸的横向倍率为 a、b，真实位移为 x。每对观测要求 |x + v·b − mp·a| ≤ t，同时要求 0 ≤ x ≤ 行程·a。程序消去 b，对 (a,x) 多边形做闭半平面裁剪，共用一张纸时另加 b = a。结果的 `endpoint_witnesses` 给出实现上下界的具体倍率。空区间表示给定测量与所有观测不能同时成立。全部算式使用精确分数，表中数据均为模拟测量。

## 教学需求与参考

- Fairfield University 的实验讲义要求学生先由零线判断主尺，再找吻合的副尺线，并建议用模拟器自测。图 3 的 9.15 mm 是本项目独立样例之一。借用其分步读数顺序，补充非唯一情况下的区间。讲义图像与模拟器均未收录。[Fairfield 实验讲义](https://angelabi.github.io/GenPhysLaboratory/verniercaliper/)
- Mitutoyo 的 *Quick Guide*, PG18，用 4.00 mm 主尺加 0.75 mm 游标读出 4.75 mm。测试复现相同分辨率与读数；纸片省略夹爪、深度杆、刚度和装夹误差。该制造商保留手册版权，本项目只重建数值关系。[Mitutoyo 读数示例](https://www2.mitutoyo.co.jp/eng/useful/E11003/pageindices/index20.html)
- Eduardo J. Stefanelli 的构造图 1 与图 2 分别演示 10 跨 9 及 12 跨 13 的两种关系。这里分别构造有符号线坐标，逆向采用向左编号的直线尺。原图的量角器机构、角度单位和交互模拟没有移植。[Stefanelli 构造说明](https://www.stefanelli.eng.br/en/vernier-caliper-construction-characteristics/)

**证据界限**　学校实验讲义与厂家示例直接支持分步读数教学的存在。放大纸模、双向和容差讨论会帮助哪些课堂，是本项目的推断。尚未开展教室或真实打印实验。

## 运行与核验

生成、模拟与反演只需 Python 3.10+ 标准库，运行时离线。完整测试另用 PyMuPDF（导入名 fitz）读取实际 PDF 矢量。测试环境另用 Poppler 将两张 PDF 光栅化检查。纸模只用 PDF 的标准字体，程序与图形均为本项目原创。

```sh
python3 -B vernier.py --help
python3 -B -m unittest discover -s tests -v
```

[测试与阶段记录](docs/stages.md) · [格式与用例](examples/lesson.json)

[独立评审、问题与复验](docs/reviews/README.md)
