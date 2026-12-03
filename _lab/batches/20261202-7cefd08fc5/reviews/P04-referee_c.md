# P04 · Depletion passes · 复现与反例

referee_c，第三独立科研评审。冻结提交 b0bda388，在 /tmp/7ce-freeze/v1/P04 的临时副本运行。`python experiments/reproduce.py /tmp/refc7/p04results` 通过 8 组实验、800 个独立概率对照、6 组运行时拒绝条件，最大概率绝对差 3.05e-16。profile.csv 与 summary.json 逐字节复现。FSA 数据最优整数为 238，p=0.3215686274509804，阈值支持 195–370。

另对高上限、最大轮数、全首轮清空条件，用 Python 精确整数 math.comb 和逐轮条件二项式重新求起点、终点及扫描峰的对数似然，结果如下。命令入口均为 `node cli.js '<counts>' <cap>`。独立算法对每个 N 取 R=N，按每轮 c 累加 log(comb(R,c))+c·log(p)+(R-c)·log1p(-p)，零系数的对数项取零，此后 R 减 c，p 为总捕获数除以全部 R 的和。

|输入|上限|扫描峰|支持集合|上述点最大绝对对数偏差|
|---|---:|---:|---|---:|
|0,0,2|50000|50000|2–50000|1.33e-13|
|3750,2500,1900,1500|18000|13509|13108–13963|2.65e-10|
|前 59 次零，第 60 次 350|50000|50000|19339–50000|2.96e-11|
|50000,0|50000|50000|50000|0|

实际用 Chromium 打开本项目，填入 0,0,2，cap 50000，点击 Fit survey。页面输出 “0.0% at cap”，以及 “The best scanned abundance hits the cap. A finite peak and upper endpoint are unresolved.”。上限说明正确，但正数 p=2/150000，即 0.001333333…%，被显示为零；观测到捕获的模型在 p=0 下概率为零。作为课堂解读的输入，应采用自适应小数位或明示小于显示阈值，仍能区分零与正概率。复验正小值、确切 0 和确切 1，同时确认统计内核和上限警告不变。

## 终审 · V3 8ecddcb2

先查看 evidence/v3/small-detection.png，随后运行 `python experiments/browser.py /tmp/refc-final/P04-browser`。桌面与窄屏中 [0,0,2] 在 cap=50000 能读到 0.00133% at cap，确切零及一的格式独立检查通过，全零样例显示无法识别。原概率显示误读关闭。

`python -B experiments/reproduce.py /tmp/refc-final/base04` 与 `python -B experiments/tail.py /tmp/refc-final/out04` 通过。21 个 Decimal 对照在 10¹² 处与极限最大差 2.269e-9，94,048 个额外点无上界违反。相同总捕获量 [12,5,3] 的远尾排除，[3,5,12] 的远尾保留；[77,50,37] 在 cap=164 给 undetermined，cap=800 给 excluded。

额外生成 32 组 2–10 轮、每轮 0–23 次捕获的调查。对每组 cap+1、cap+5、3cap+13、10⁵ 与 10¹²，分别用 75 位 mpmath 对数 Gamma 直接算条件最大化似然，并将各自极限 C(log(C/k)−1)−ΣlogΓ(cᵢ+1) 与模型对比。160 个搜索外候选均未违反上界，极限最大绝对差 4.2633e-14。所证是充分大丰度的支持分类，上界跨阈值的仍为未定，未推断具体尾部起点。终审通过。
