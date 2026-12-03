# 轮廓对位独立运行审查

基线 f9edf348。评审人为批次负责人，未参与字形算法、样例或编译实现。Python 3.12.14。直接运行项目中的 `python -B demo.py --out /tmp/glif-demo-root713`，实际走过双 UFO → 补丁 → 新版轮廓和中间位置 → 编译可变字体 → 定位 wght=550 字形。字符 B 有三个轮廓、33 个点。修正后循环等价，GLIF 中间点误差 0，实际字体舍入误差最多 0.5 单位。另运行 `python -B -m unittest -q`，5 项通过。

从仓库根运行 `python _lab/batches/20261202-713f199d/reviews/P07/upm_probe.py glif-correspondence--713f--p07`。将同一 designspace 两个源的每 em 单位数设为 1000、2048，分析仍产生 ready，写入给定中间位置成功。两者单位不同会导致呈现的插值在物理比例上失真。直接 GLIF 无法取到 UPM 时文档已有说明，UFO 路径则应校验。另将补丁改为合法 JSON 空列表，apply 退出 1、抛出 AttributeError。目标是清晰诊断、退出且不生成半成品。

两项具体反例已交 P07 修正。最后还应比较人工选择歧义的体验和预览证据。
