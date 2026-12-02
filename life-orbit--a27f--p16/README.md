# Life Orbit · 生命游戏轨道判别器

把一份 Conway Life 的 RLE 放到无限空白平面上，寻找整幅图形第一次按原朝向重现的时刻。程序返回首次进入周期的代数、最小周期及每周期位移。一个滑翔机每四代向右下移动一格，闪烁器每两代回到原位。图形消失时单独报告灭绝。需要 Python 3.10 或更新版，仅用标准库。

```sh
python3 orbit.py classify examples/glider.rle
python3 orbit.py classify examples/glider.rle --json > glider.json
python3 orbit.py verify examples/glider.rle glider.json
python3 orbit.py classify examples/glider.rle --generations 3
python3 orbit.py sample examples/glider.rle glider.json 1000000000000000000
python3 -B demo.py
```

```text
spaceship  generation=4  population=5  first=0  period=4  drift=(+1,+1)
```

文件左上角是 (0,0)，x 向右，y 向下；后续状态允许负坐标。每次同步更新，恰有三个活邻居时诞生，已有活细胞在两个或三个活邻居下存活。命令读 UTF-8 RLE，要求 x/y 头、可选规则 B3/S23（也接受 23/3）、b/o/$ 运行与末尾 !。忽略空白行和一般注释，拒绝扩展坐标与规则指令。输入上限 1 MiB，每维和运行长度上限十亿，未列出的尾部或行内空位均为空。行末 $ 可恰好完成最后一行。

## 观察预算

| 选项 | 默认 | 硬上限 | 含义 |
| --- | ---: | ---: | --- |
| `--generations` | 512 | 100000 | 允许检查的最后一代，含该代 |
| `--cells` | 4096 | 20000 | 单代允许进入判别流程的活细胞数 |
| `--history` | 100000 | 1000000 | 历史里所有已保存形状的活细胞数之和 |

预算均可取零。先检查单代人口与灭绝，再查已见形状、代数上限、能否保存当前形状。等于已存形状时无需追加保存。超预算返回 `unknown` 和触发条件；例如预算 3 代不足以认识滑翔机。它仍是成功的有限观察，命令退出 0。格式错误或证书不匹配退出 2。输入本身超预算时，读者计完人口并核验剩余语法，无需展开巨大运行。历史以逻辑坐标数计费，进程还使用邻居计数表和 Python 容器内存。

## 证据的含义

比较平移到左上边界原点后的完整坐标序列。哈希表用完整序列验证相等。旋转或翻转会改变形状。第一次重复与该形状第一次出现给出暂态长度和最小周期。有限确定性演化与平移可交换，因此相同位移会在后续每个周期累积。JSON 含原始文件的 SHA-256、观察预算、两端的绝对活坐标和观测数据。verify 从指定 RLE 的第零代重放并比较整份证书。灭绝保留首次空代；未知结果只能重放具体的停止位置。

示例使用经典 block、blinker、Richard K. Guy 的 glider，以及 R-pentomino 的标准几何布局。单细胞及带远端单点的方块用于展示灭绝和暂态。源码独立实现。[Golly 的 RLE 与 R-pentomino 示例](https://golly.sourceforge.io/Help/formats.html) · [滑翔机发现与周期](https://conwaylife.njohnston.ca/wiki/Glider) · [周期定义](https://conwaylife.njohnston.ca/wiki/Period)


## 用证书取样

`sample` 先重放并核对证书，再返回目标代的绝对坐标。对于已知周期，先算从周期入口到目标的完整周期数，按位移平移，再模拟余下的相位。灭绝后直接给出空集。暂态内按实际步数重放。目标代范围为 0 至 10¹⁸，JSON 坐标使用整数，读取大坐标的客户端应保留任意精度整数。未知结论不能用于该命令。

十连线在第 2 代进入周期为 15 的振荡轨道，到第 17 代才首次复现。轻量级飞船每四代向左两格。两者都可以在真实 CLI 演示中核对。[十连线与 pentadecathlon](https://conwaylife.njohnston.ca/wiki/Pentadecathlon) · [轻量级飞船](https://conwaylife.njohnston.ca/wiki/Lightweight_spaceship) · [演示输出](evidence/demo.txt)

## 复验

```sh
python3 -B -m unittest -v
python3 -B experiment.py
python3 -B demo.py
```

稠密参考逐帧画成位图，检查全部 512 个 3×3 初态、128 个固定种子随机初态及 8 种变换。V3 取样测试逐代核对七个夹具的前 28 帧，覆盖暂态、消亡、正负位移与长周期。[实验与参照](docs/references.md) · [迭代记录](docs/stages.md)
