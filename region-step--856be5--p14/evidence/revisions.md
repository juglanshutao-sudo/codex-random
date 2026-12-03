# 宏步回放修订

V2 对独立报告 SYS14-1 的原始模型在普通和优化解释器重跑，内部事件出队改为显式语句。SYS14-2 按 W3C §3.5.2 在装载时检查 event 或 target；空迁移立即返回模型位置和退出码 2。

V3 对照 W3C 的合法目标配置规则加入正交区域的多目标迁移、联合退出域和缺省区域补全。印刷机样例输入 restore 后同时处于 inkReady、plateReady、quiet；重复、祖先后代及串行互斥目标均拒绝。运行 python -m unittest discover -s tests 及 python -O -m unittest discover -s tests，各 21 项通过。继续保留 README 的控制模型子集边界。
