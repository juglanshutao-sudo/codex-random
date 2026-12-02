# 焦散光谱册 · V3 独立终验

任务 20261201-deda2bae:/root/review_works，未参与项目实现。冻结提交 `c05508111d79e9e732622cfdc8aa965e6349dd93`，项目树 `d07800a0c9c388bf1b869229f5cc6017e03bcc3d`。

独立复验通过。Linux、CPython 3.12.14、NumPy 2.3.5、Pillow 13.0.0。V1 有效标题裁切已修复；V3 的光束终止于再次碰镜的位置，计算与输出一致。

- 先生成并打开原反例 THE WANDERING MIRROR 的 240、960 宽图，实际查看新增截光对照和三联图，记录在 final-visual.md。字母 R 完整；标题墨迹最右横坐标 222、921，相应右边距 17、38px。看图后再读取碰撞实现并运行数值测试，保留了盲看顺序。
- 独立构造半轴 1.7、0.58 的椭圆，在 128 个边界点作斜向内射线，以二次方程解的非零根对照折线交点。256、512、1024 条边的最大弦长误差分别为 1.7421e-4、4.1486e-5、1.0429e-5；增密后误差收敛。另构造距离 1 和 3 的双交点，正反两种顶点顺序都取 1。随项目的圆镜检查在 1025 点误差 1.87e-6，开口和反向检查通过，偏心样例有 357/401 条被截短。
- 新路径中用三份实际配方再次渲染三张 960px 印版和 460px WebP，四件与发行版逐字节相同。逐帧解码 48 帧，总长 3984ms，循环标志为无限。见 final-geometry.txt 和 final-regression.txt。模型执行单次反射后遇镜停止；有限折线精度及未继续求第二次反射属于已明确的适用范围。

## 普通克隆复现

在含本批评审档案及冻结提交的仓库根目录执行。以下只把指定提交的单个项目解出到临时目录，评审脚本从当前交付版读取。所有脚本保留无参数时读取原快照的用法。本次实际另复制到 `/tmp/deda-works-v3/relocated/optics`，以该新路径作为参数重跑下列关键复核。

```sh
revision=c05508111d79e9e732622cfdc8aa965e6349dd93
project=catacaustic-folios--deda--p12
checks="_lab/batches/20261201-deda2bae/reviews/P12"
test "$(git rev-parse "$revision:$project")" = d07800a0c9c388bf1b869229f5cc6017e03bcc3d
work=$(mktemp -d)
git archive "$revision" "$project" | tar -x -C "$work"
python -B "$checks/final-geometry.py" "$work/$project"
```
