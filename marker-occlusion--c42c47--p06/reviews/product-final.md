# 遮挡帧修复台 · 独立产品终验

签署人 `/root/practical_review`。冻结提交 `0043af85006c16ee2449543a41aafcaed6d1c603`，项目树 `f6d4eee134e6c2c96405e71e1c0f8d552a3d82f5`。在独立复本上运行，未修改产品实现。

**终验通过。单侧证据与导出图的选段决定均已关闭。**

环境为 Python 3.12.14、ezc3d 1.7.2 和 Matplotlib Agg。使用原初审的 masked.c3d、原始 pelvis.c3d 及第二试次 pelvis02.c3d。在冻结项目副本运行：

```sh
export PYTHONPATH=/tmp/c42p06-deps
python verify.py
python repair.py samples/masked.c3d --target R.ASIS --donors L.ASIS R.PSIS L.PSIS --cal 0:44 --out BEFORE
python repair.py samples/masked.c3d --target R.ASIS --donors L.ASIS R.PSIS L.PSIS --cal 0:44 --select 295:309 --out AFTER
python experiment.py HOLDOUT
diff -qr research/v3 HOLDOUT
```

原 64 帧左 15／右 0 的刚体反例现在被判 right_support。镜像反例判 left_support，双侧各 15 个可靠点可用，左侧与校准重叠只余 2 个点、或一侧误差越界分别有独立拒绝原因，试次首帧缺口也拒绝。实际步态 80–94 的左右 P95 为 22.62／18.82 mm；125–129 为 7.46／7.02 mm，拒绝原因清楚显示为少于 3 个供体；295–309 为 6.95／6.34 mm，可选。

亲自打开刚生成的两份图，未选版本明示“0 frames written to TRC”和 Candidate，选中后显示“15 frames written to TRC”和 Applied。图、patch.csv、review.json 及重新解析的 374 行 TRC 状态一致，确实只写入 15 个目标帧，另外 1,481 个标记帧保持原值。选段相对原始真值 RMSE 6.021 mm。拒绝段或已有输出目录的写入退出码为 2。

两试次的 96 个窗口、1,600 组逐帧误差与冻结研究结果逐文件一致。5 帧窗中线性插值对两个试次各胜 16/16；30 帧两侧都充分的子集分别只有 4 窗和 2 窗，刚体各胜 4/4 和 2/2。这些是两次步态试验的覆盖结果，尚无现场操作者或不同动作类别验证。
