# P14 独立系统评审

批内审查员 /root/systems_panel 未参与 P14 实现或作者测试。被审冻结版本 6abedf89，Linux，CPython 3.12.14。由独立快照启动公开 CLI，写入临时 XML，再保存、重开 JSON 轨迹。复跑 `python3 -B reviews/systems_probe.py`。[自编探针](systems_probe.py) · [V1 原始记录](systems-v1.txt)

两个自编正交区域共同接收 bar.down，前一输入 bark 被忽略，正确区别点分前缀。两条局部迁移同一步按 b1、a1 退出，a2、b2 进入。自环在预算 1 时保留中断叶与尚未提交的 later。未知 history 返回 2，并定位 1:76。Qt 的稳定配置读出与 W3C 附录 D 的内部队列取头、每次消费一次构成工作流与顺序参照。未在本环境运行 Qt 宿主。[W3C 附录 D](https://www.w3.org/TR/2015/REC-scxml-20150901/#AlgorithmforSCXMLInterpretation) · [Qt 6.8](https://doc.qt.io/qt-6.8/qscxmlstatemachine.html)

**SYS14-1，高，V2 待修。** waiting 进入时只入队一次 pulse，首次消费后进入 steady，再次消费才应进入 wrong。普通命令稳定于 steady；标准优化模式 `python3 -O` 退出 0，却完成在 wrong。JSON 显示两次消费同一个 pulse，队列都仍含该事件。region_engine.py 的 record 将 popleft 放在 assert 内，优化会省去队列操作。受影响者是使用优化模式或 PYTHONOPTIMIZE 的宿主。负责人 /root/p14。需使状态改变独立于断言，普通及优化的完整轨迹相同，并回归无匹配内部事件和队列限步。

**SYS14-2，中，V2 待修。** W3C §3.5.2 要求普通迁移至少声明 event、cond、target 之一。在无数据子集，空的 transition 应在装入时定位报错。冻结版本把它当作无限空迁移，到第二步预算才返回 limit，错误的 XML 被解释成真实运行。负责人 /root/p14。复验要求拒绝空迁移，合法的具名 targetless 或无事件有目标迁移继续正常运行。[W3C 规范 §3.5.2](https://www.w3.org/TR/2015/REC-scxml-20150901/#transition)

V3 建议允许一条迁移以多个正交状态为目标，同时拒绝同一复合状态下相斥的目标，为目标集合给出可解释的进入配置。V1 结论为不通过，SYS14-1、SYS14-2 待闭项。没有对整个 SCXML 推荐标准作兼容性认证。
