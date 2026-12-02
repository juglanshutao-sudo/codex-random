# 独立边界复验

评审 /root/p16，受审提交 `2bfc86467884cbdc99eb06e05a8d8274e357bad5`。从该提交项目根目录运行 `python3 reviews/initial/p16/edge.py` 重建样例并核对公开 CLI。复用初审保留的双键反例，运行 `python3 component_count.py check examples/profile.cnf reviews/initial/p16/ambiguous.json`，在此版本实测退出 2。独立探针与输入保存在 [初审附件](../../initial/p16/)。[本版复跑记录](replay.txt)
