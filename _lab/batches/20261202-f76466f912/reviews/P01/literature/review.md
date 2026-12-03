# P01 研究问题与文献独立评审

批次 20261202-f76466f912，评审 /root/qa_literature，负责人 /root/p01，V1 d45feaf3f03ddc00884429152acfcbfe9741ab69。Linux 6.18.64 x86_64，CPython 3.12.14，Git 2.56.1。使用 git ls-tree 与 cat-file 单独导出受评快照在 /tmp 运行。2026-12-02 完成首轮，建议修改后复验。

## 原文与假设

Godolphin 与 Godolphin 的原稿 §2.1 将最小处理重复数作为 block breakdown number 的上界。该量是使设计失联所需删除的最少整块数。§2.2 在二槽情形通过处理共现给出下界，例 2 比较效率及抗删性。因而设计允许任一单块丢失只能推出崩溃数至少 2。本登记实例的最小重复数刚好是 2，可再推出稳健的 18 种设计恰好都在丢两块时可能断开。这个结论依赖本例的重复数，不能推广为任意稳健设计一律只能丢一块。[原稿机构存档](https://openresearch.surrey.ac.uk/esploro/outputs/journalArticle/The-Use-of-Treatment-Concurrences-to/99516896902346) [期刊 DOI](https://doi.org/10.1111/anzs.12119)

另读 Bailey 与 Cameron 的全文，图对比方差桥接使用固定效应同方差模型。参照 SAS 示例是七处理七块、块长三的 BIBD；这一级验证的是均匀设计的精度，不能代替桥丢失时的可估性检验。P01 的独立同方差、固定可加效应、块内二元与确定性整块失效限制写得清楚。没有把方差系数解读成观察到的处理效果。[图论综述](https://arxiv.org/pdf/1111.3768) [SAS 示例 14.7](https://support.sas.com/documentation/cdl/en/qcug/66857/HTML/default/qcug_optex_sect038.htm)

## L01 · 一次操作与一个去重设计的计数分母

位置为 aftershock.py 的 frontier 与 README 的 54、23、18 三个数字。独立枚举每个合法槽位交换，把无标签的边多重集作为键并保留重数，逐个治疗划分检查跨割边数。成功动作 36/54，成功设计 18/23，原设计由 10 个动作重现，其他 22 种各两次。三个精度档次的动作数为 8、16、12，其设计数为 4、8、6。两种取样的结果明显不同；现有结果只留每个设计的 example_swap，无法直接从导出汇总核验随机合法动作的比例。现有去重计数正确。建议保留每个候选的交换重数与两种选择单位，并说明没有使用失效概率模型。负责人 /root/p01，等待新版 CLI、汇总守恒和重数复查。
