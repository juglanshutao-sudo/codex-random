# P08 侧车溯源簿 · 独立终审通过

批次 20261202-513aa26c7a；审查人 /root/practical；冻结提交 `681795f9e58c2b7cd44c601f3e2ea45cee82dbf9`。从该提交导出运行。Linux x86_64、Python 3.12.14，独立的物化对照使用 PyBIDS 0.22.0，采用空影像、validate=False。核对 impact.py 的 relocation_destination、preview、export，以及 inheritance.py 的索引拼写诊断与两版目录候选链。

首轮 run-1 / run-01 反例仍按公开逐字规则归为 out_of_scope，但现在导出 exact_matches=0、运行编号原始两种拼写和相应扫描路径。另有 task 或 sub 的差异时不冒充匹配。原有 null、false/0、深浅覆盖、来源独变、歧义、重开回归也通过。

独立构建 3 个参与者、4 份图像、根层共享 TR 和局部侧车。把局部 sidecar 从 sub-01 移到 sub-02，并修改 TR 与 FlipAngle。另复制一份数据树，实际在副本删除旧路径、写入新路径。分别对两棵实体目录调用 PyBIDS.get_metadata，得到八次扫描结果，与预演 JSON 的最终键值逐项核对。sub-01 的 TR 从 3.0 恢复为 1.5，FlipAngle 消失；sub-02 的 rest 扫描从 1.5 改为 2.2 并新增 FlipAngle=55；该参与者的 movie 和 sub-03 维持 1.5。CSV 及 JSON 可重开。目标路径已存在时退出 2，无报告残留；移到根层并造成同层冲突时退出 1，三份 rest 扫描标记 introduced。被预演的原始物理树保留旧路径，且没有新增路径。

在已声明的 raw BOLD 树、一个侧车的替换或移动、按顶层键审查的范围内通过终审。说明页中 V1 “歧义行的两版键链留空”仍应结合 V3 移动小节理解，V3 会额外保留可解析一侧的链。本次只验证路径和元数据；未验证医学含义、真实采集设备和完整 BIDS 数据集合法性。

复验命令（项目根，末条解释器已安装 PyBIDS 0.22.0）：

```sh
python3 -B reviews/probe-practical.py
python3 -B verify.py
python3 -B verify_move.py
python3 -B evidence/v2/index_probe.py --expect-diagnostics
/tmp/p08-pybids-513/bin/python -B reviews/probe-final-practical.py
```

[首轮反例与回归重跑](baseline-final-practical.txt) · [独立物化对照](probe-final-practical.py) · [PyBIDS、移动及错误实测](probe-final-practical.txt)
