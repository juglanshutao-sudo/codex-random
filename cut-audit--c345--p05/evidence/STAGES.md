# 阶段记录

| 阶段 | 待解决问题与实际变化 | 命令、结果 | 剩余问题 |
| --- | --- | --- | --- |
| V0 | 编写整数时码转换与独立逐标签计数器，先验证每十分钟的例外和非法标签。 | python3 check_clock.py，30 名义帧率下 19782 个合法、18 个非法标签；60 下 39564 个合法、36 个非法标签；另验首小时与十分钟锚点。见 v0-clock.txt。 | 只验证时码，不覆盖事件与交接。 |
| V1 | 新增事件分组、转场/变速中断、画面区间覆盖、原行诊断、三种输出。加入四个带固定提交和哈希的 OTIO 输入以及一个混合交接案例。 | python3 verify.py，详见 v1-verify.txt。上游四镜头连续，两个外部 gap 分别 16、38 帧；混合案例导出后保留逗号和中文片名。 | 厂商扩展轨道、混合计数、跨午夜及变速重建需其他语义与外部样本。等独立评审复查支持范围和失败模式。 |

生成已保存输出：

```sh
python3 check_clock.py > evidence/v0-clock.txt
python3 verify.py > evidence/v1-verify.txt
python3 cut_audit.py evidence/upstream/gap_test.edl --rate 24 > evidence/upstream-gap.txt
python3 cut_audit.py evidence/handoff.edl --rate 29.97 --format json > evidence/handoff.json
python3 cut_audit.py evidence/handoff.edl --rate 29.97 --format csv > evidence/handoff.csv 2> evidence/handoff-diagnostics.txt
```

后三条命令都应退出 1，表示诊断已经写出。
