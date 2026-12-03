# P01 方法与实现独立终验 · V3

/root/methods，原独立初审人，未参与开发。受审提交 d3f73ec48c3e4ab94d9bc4e4c6a0130188aff897，子树 3e2c74770a31b2e2a5fc81c3149676e63da9a1cb。用 git rev-parse commit:path 比对后，按 git ls-tree / cat-file 将冻结对象导出单独运行，源码不改。环境 Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。初审证据在同目录 methods.md。

**判决：V1 的总体区间问题已闭合；支持 V3 在声明的独立同分布样本、真实下限及逐条严格限值模型内验收。**

在冻结树运行 `python tests/review_scenarios.py --out /tmp/methods551/fin01reg`。同样的一行外定低限、99 行高限，连续 U[2,5] 的 2,000 轮中，旧 Greenwood 诊断覆盖 0 轮，新总体秩区间覆盖 2,000 轮，平均宽度 10。双原子分布对应 203/2,000 与 2,000/2,000。独立随机分配 1% 低限的 10,000 轮为 4,209 与 10,000。另用我生成的随机种子 992 独立重建两种固定限设计，连续场景仍为 0 与 2,000，双原子为 206 与 2,000。逐轮检查了 strict upper 的开闭。n=100，p=.1 的秩为 5、17，完整样本的二项覆盖下界 .9556901071912229。旧诊断保留为历史对照，当前用于推断的 rank_interval 把每条区间的下端和上确界按所需次序取出。

运行 `python src/width_study.py evidence/study/settings.json --out /tmp/methods551/fin01width` 与 `python tests/width_audit.py /tmp/methods551/fin01width`，按 152,000 条逐次记录核算 76 个方法格。独立的低限档相对全样本的有限区间在 n=100、300 的平均配对宽度差为 −.30908685、−.48833801，发出且覆盖的比例为 .975、.959。另用一个检测值调用 low_limit_arm，同一条记录指定未出现的限为 no_matching_samples，指定实有的限为 whole_support，表格分母可区分未发出、全支持及有信息的结果。

与 V1 的程序和协议对照，完整潜变量秩基线与其逐行界的包含关系可解释 100% 覆盖的代价。子组缩宽结论依赖事先指定报告限和与浓度无关的分配；观察数据事后挑选较窄区间、重复井或测量限有误均超出保证。旧 Greenwood 输出的覆盖缺陷仍可由诊断字段重现，但不影响现行总体区间判决。
