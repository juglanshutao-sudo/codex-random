# P16 问题与文献独立终验

终验通过。评审者 `/root/review_theory`，2026-12-03。冻结提交 `336920009160a1150b7ff39df05314aeb4d16225`，项目树 `1236b60544b803a4adeeba3d672de241f667eff6`。在 Linux x86_64、Python 3.12.14 中以 git ls-tree 和 blob 核验文件身份，在 /tmp/theory-final16-9b6d7c 的单独项目副本复验。

## 六例改变了什么

V1 提出在同一曲面、同一方格和同一方向上改变局部起点。V3 固定 h=[1,3,2]、v=[2,3,1] 和起始格 2。设两轴速度均为 q，首次可能到达右边及上边的时间分别为 (1−x)/q 和 (1−y)/q。用独立 Fraction 运算比较这两者，再将 h、v 的像列直接复合并求方格 2 的循环，逐项对照六份 JSON，所有断言通过。

| 局部点 | 回合边词或首触 | 回合置换的像列 | q=1 终止时刻 | q=2 终止时刻 |
|---|---|---|---|---|
| (1/2,1/3) | 右、上 | [2,1,3] | 首返 2 | 首返 1 |
| (1/2,1/2) | 同时触东北角 | 回合未完成 | 首触 1/2 | 首触 1/4 |
| (1/3,1/2) | 上、右 | [3,2,1] | 首返 1 | 首返 1/2 |

两项复合置换都有一条二循环、一条不动点。起始格 2 在两者中分别落入二循环和不动点，解释了为什么只改局部点即可改变周期。在非顶点的两组中，两个首次穿边的时刻为 1/2、2/3，加倍速度后为 1/4、1/3。顶点两组终止于方格 2 的同一东北角；三张方格共享一个 6π 顶点，χ=1−3=−2，亏格 2。结果支持标记曲面上的首触/首返实验，固定六组样本无法估计一般方向中的概率。[原始置换示例](https://flatsurf.github.io/surface-dynamics/examples/square_tiled_surfaces.html) · [Zorich，顶点与交换子](https://math.uchicago.edu/~masur/zorich_leshouches.pdf#page=98)

## 文件复跑与界面复核

分别运行 `python -B tests/test_solver.py`、`python -B tests/test_certificate.py`、`python -B tests/test_study.py`，通过 5、2、1 项。另运行 `python -B tests/experiment.py`、`python -B study.py`、`python -B study.py --html`，将标准输出写入临时文件。重开后与冻结的 experiment.csv、order-study.json、order-study.html 分别逐字节相同。

浏览器实测命令为 `python -B voyage.py --serve 17419` 及 `python -B tests/study_browser.py http://127.0.0.1:17419 /tmp/theory-final16-9b6d7c/shots`。Chromium 156.0.8078.79 在桌面 1320×980 和触屏 390×844 都能访问六种状态，逐段检查进入下一格的坐标、拓扑与终止时间，下载的证书保留了所选输入。移动端将自包含 HTML 字节载入断网浏览器，外部请求数为 0；此次没有用操作系统双击文件。
