# P04 独立终验 C

审核人 `/root/research_reproduce`。受审提交 `4c0c6467b4ec9f224993cef62df28582e9a6044a`。Python 3.12.14，所有运行均来自冻结子树的干净临时副本。

**结论。** 通过。V1 断点输入被覆盖的问题已关闭。

```sh
project=halftone-strip-state--0f263e--p04
scratch=$(mktemp -d)
git -C /workspace/lab-41 archive "4c0c6467:$project" | tar -xC "$scratch"
cd "$scratch"
python -B strip_lab.py study --out my-study
python -B -m unittest -v test_raster test_outputs test_stream
python -B reviews/reproduction/probe.py
diff -rq my-study evidence/study
python -B edge_reference.py my-study/rasters.npz edge-ref.csv
cmp edge-ref.csv evidence/v3/edge-reference.csv
python -B stream_benchmark.py --out tall-run.json
```

完整冻结实验输出逐字节重现。独立从 160 组原始位图重算接缝 RMSE，最大差为 2.1×10⁻¹⁷，均值差为零。主试验的接缝指标中位增幅为 76.40576%，最大绝对整图偏差为 1.33451 个百分点，联合主假设仍被拒绝。80/80 个传递状态组合精确。原先把同一 JSON 用作恢复输入和点阵输出的调用现在返回 2，文件逐字节保留。12 项测试通过。

V3 以 6 个独立进程运行 383×12,001 的 P5，其中整图与四条 P4 带拼接得到相同的 576,048 个栅格字节。负载 SHA-256 为 `352b68cfe2780c89e8a671c8bd9c017552f1edb699d40692250d32f08f0bdeb1`，与冻结证据一致。各段实测最大像素块高度 1、17、31、2 行，整图基线为 32 行。边缘参照重算得到的 CSV 字节一致。

额外以 `arange(31*13).reshape(31,13).astype('uint8')` 构造奇数宽灰度图。先用 PNG 的 part 输出前 7 行，再用 P5 的 stream 从该处以 3 行块继续到 26 行，最后回到 PNG 的 part 恢复尾段。三幅拼合与单次整图输出相差 0 像素。以第 7 行断点的硬链接用作 stream 位图目标，返回 2，原 433 字节完整。实验只覆盖固定源文件的线性灰度；每次恢复仍完整读取源像素作身份校验，RSS 数值依机器而异。
