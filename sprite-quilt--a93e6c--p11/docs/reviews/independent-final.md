# Sprite Quilt 最终独立复验

任务 20261201-a93e6c-P11。原评审人 /root/review_runtime，角色 rruntime，2026-12-01 UTC。由 git archive 单独解包 e85730127f3029986a3fda0f5f3e0ec0fadcfea2 的项目子树。Linux 6.18.64 x86_64、Python 3.12.14、Pillow 13.0.0。以下命令均从独立目录运行。

**结论：建议通过。** 初审中 1001 ms 校验误报及 V1 元数据滞后均可关闭。project.json 当前为 V3。新延边能力在单页纹理的基础层通过验证。

- 重跑 `python -B evidence/v0_probe.py`、`python -B tests/acceptance.py` 与 `python -B tests/render_edges.py`，均退出 0。再次用初审的 13×7 四帧工程执行新建、编译、移走源与预览、从 atlas 两文件恢复、改变像素与顺序时长、重新编译；原来的透明 RGB、半透明像素、空帧、重复名字可恢复。装箱过小或偏移损坏会报错，修正输入后相同目标路径可重试。
- 将全部 1–65535 ms 中经 Pillow 浮点换算不能恰好表示整数的 1472 个时长各作为一帧。真实 build/check 均成功，独立按 APNG fcTL 字段解出全部相应有理数。原 1001 ms 最小复现也从初审的退出 1 变为退出 0。再将录制文件第一帧的 fcTL 从 1001 改成 1002、重算 PNG CRC，check 正确退出 1。核查 quilt.py 的误差界为零相对误差、1e−8 ms 绝对误差。
- 新建三个不同的 1×4、4×1、3×3 图块，带非均匀的低透明度 RGB 及一个内部透明点。分别 build、build --extrude。新代码 paste_tile 对边和角的延伸经独立坐标钳制核对，共 61 个中心与外围像素全部一致。两模式图集同为 8×9，映射矩形与时间线一致，APNG 预览逐字节相同。运行 check --source 与 restore，核对源画布逐字节 RGBA，包括全透明的隐藏颜色。
- 图集仍为单页固定一像素间隔，未测 mipmap 或具体 GPU 的显示性能。此范围与当前 README 一致。

同组原始运行日志末尾附完整独立构造脚本。未改动被审实现、样例或证据。
