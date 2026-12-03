# P04 分条印刷 · 独立复验 C / V1

批次 `20261202-0f263ef70aef`。受审源码 `c7e6cf739a56a9d19db99e0690ee349e15b4fd8e`，项目树 `610e676b802849cd8187eb09420ce5418f317fc5`。在该提交的子树副本运行。Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Pillow 13.0.0、Matplotlib 3.10.8。

## 实际运行

```sh
repo=/workspace/lab-41
project=halftone-strip-state--0f263e--p04
scratch=$(mktemp -d)
git -C "$repo" archive "c7e6cf7:$project" | tar -xC "$scratch"
cd "$scratch"
python strip_lab.py study --out my-study
python strip_lab.py compare evidence/study/images/ramp-source.png --height 31 --phase 7 --out my-ramp
python -m unittest -v test_raster
python strip_lab.py part evidence/study/images/edge-source.png --until 31 --state-out row31.json --out first.png
python strip_lab.py part evidence/study/images/edge-source.png --resume row31.json --out rest.png
diff -rq evidence/study my-study
cmp row31.json evidence/checkpoint/row31.json
python -B "$repo/$project/reviews/reproduction/probe.py"
```

完整实验输出目录逐字节一致。6 项单元测试通过。前 31 行与后 113 行拼回原图，与冻结的 edge-full.png 有 0 个像素不同。渐变图高度 31、相位 7 的案例得到 4 道内部接缝，两种策略的 RMSE 分别为 0.00671217、0.01196430，重置改变了 7,968 个像素。

## 从位图重算主结果

独立脚本解包 160 组源图、整图和分带位图，用显式 17 点高斯核和对称填充分别卷积两轴。逐项对比发布的均值、接缝 RMSE 和像素差计数，RMSE 最大绝对差为 2.1×10⁻¹⁷，均值与像素差计数全部一致。80/80 个传递状态的组合重现整图。主实验的 16 对样本中，12 对的接缝 RMSE 至少升高 25%，中位增幅为 76.40576%。最大整图偏差为 1.33451 个百分点，超出 1 个百分点上限。依照事前判据，应拒绝联合主假设。测量针对这些线性灰阶和数字点阵。

## 可复现问题与处置

**中等，断点文件可能被覆盖。** 在临时目录以 35×23 的灰度图保存第 17 行断点，再以同一路径作为 `--resume` 和 `--out`。命令返回 0，将 JSON 断点替换为 PNG。调用者无法用原文件重新开始。应在写首个输出前校验二值图输出与输入断点的解析路径，并加上确认返回非零且 JSON 原字节保留的回归检查。冻结样本使用不同路径，研究结果可复现。独立脚本在隔离的临时目录演示该问题。
