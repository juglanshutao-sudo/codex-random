# 来源与能力对照

| 可复核材料 | 在来源中核对的位置及内容 | 本作如何对照 | 范围差距 |
| --- | --- | --- | --- |
| [Dung 1995 论文](https://cse-robotics.engr.tamu.edu/dshell/cs631/papers/dung95acceptability.pdf) | 印刷页 327–330。推论 12 确保存在 preferred；定义 13 要求 stable 攻击集合之外的所有论点；引理 15 以单点自环区分两者；定义 20 与定理 25 给出 grounded 的不动点及包含关系刻画。 | 主程序按定义计算，三值交叉验算另从合法完全标号的 IN 集导出结果。互攻二点重现例 22 的空 grounded，有向三环与空图验证两个空结果的区别。 | 论文包含无限框架、连贯性与应用理论，本实验只求有限小图的三种外延。 |
| [ASPARTIX 的 Dung AFs 页面](https://dbai.tuwien.ac.at/proj/argumentation/systempage/dung.html) | “Input Format” 的首张示例图有 a,b 互攻以及 c → b。“Usage with DLV” 区分勇敢推理与谨慎推理，并说明正反见证；“ICCMA Interface Versions”列出模式 DS/DC/EE/SE/CE。 | 将首张示例图的公开边关系转录为 samples/aspartix.json。求得三种外延均为 {a,c}。查询 a 时能看到 b → a，以及 a → b、c → b 两条反击。既可查归属，也能核算外延计数。[实录](evidence/v1-aspartix.txt) | V1 使用公开图。V3 增加 CE/SE/DC/DS 及下方 24 次真实编码对照。ASPARTIX 仍覆盖更多语义和 APX 输入。 |
| [ICCMA 2023 结果报告](https://iccma2023.github.io/argapp23_slides.pdf) | PDF 第 3 页列 DC、DS、SE，注明 2021 起不赛 GR 且 2023 不列 EE/CE。第 9 页要求主赛和不限组对 DC 的肯定答案、DS 的否定答案给见证外延。第 10 页动态接口可改图再查询；第 15 页区分验证包含关系和验证外延资格。 | 把见证作为可读 JSON 数据，逐个校验成员关系及实际攻击边。添加或撤回一条边即可比较改前改后，直接模拟最小的一次动态问询。 | V3 按弱连通分量复用局部解，输入输出继续采用自定义 JSON。赛事采用专门的求解器接口、资源限制与独立检验证书。本项目没有竞赛性能或接口兼容性结论。 |

ASPARTIX 的查询示例和 ICCMA 的见证输出规范共同提供可核验的教学工作流依据。除标明来源的 ASPARTIX 图及论文所讨论的基本结构，样例均为合成图。“有顶棚”听证情境用于演示反驳链。

## V3 实跑公开 ASP 编码

使用 clingo 5.8.0，令模型数参数为 0（枚举全部）。将每张图逐点映射为整数标识，写入 arg/att 事实。三个原始编码分别单独运行；从模型提取 in/1 并还原名字，逐个比较完整外延清单。对 ASPARTIX 首例、互攻图、三环、不等极大集、空图、标点名称、听证样本改动前后共 8 张图全部一致。比较脚本给每份来源设置 SHA-256 检查，原始编码置于外部缓存。比对限定于这 8 张图及给定软件版本。

```bash
python3 -m venv /tmp/p13-reference-env
/tmp/p13-reference-env/bin/python -m pip install clingo==5.8.0
/tmp/p13-reference-env/bin/python -B compare_aspartix.py /tmp/p13-aspartix
```

首次运行需要联网获取三份作者公开编码，缓存命中后可离线重跑。日常 CLI 及两套本地测试仅需标准库。[grounded 编码](https://dbai.tuwien.ac.at/proj/argumentation/systempage/dung/condLit_ground.lp) · [preferred 编码](https://dbai.tuwien.ac.at/proj/argumentation/systempage/dung/prefex_gringo.lp) · [stable 编码](https://dbai.tuwien.ac.at/proj/argumentation/systempage/dung/stable.dl) · [含校验值的实跑记录](evidence/v3-aspartix.jsonl)
