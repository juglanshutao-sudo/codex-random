# V2 留一泄漏复验

复验 /root，未参与代码修改，2026-12-02 日本标准时间。在提交 4cdb387de0b733ed0ad1b9bb5f5f68427073427e 的独立归档内执行原方法评审的 science_m_probe.py，Python 3.12、SciPy、NumPy。理论浓度恰为 4，目标线成功数取 0 和 10 时均得到 Beta(1.2,2.8)。对全套存档计数改变目标值后，先验变化数从 272 降为 0。输出见 v2-independent.log。该问题在此版本关闭，正式终验需覆盖 V3。

在 V3 60ec3c715d42b0eb7e88e1f68f54740c1bdb0797 的独立 git archive 中再跑 checks.py、study.py、exact_baselines.py、counterexample.py。12 项检查、主研究和后续实验完成。生成的 840 行区间表、精确基线、分臂消融和积分网格敏感性表均与仓内逐字节相同；见 v3-checks.log 和 v3-study.log。
