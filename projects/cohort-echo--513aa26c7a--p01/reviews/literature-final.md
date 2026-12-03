# P01 文献与问题终审

20261202-513aa26c7a/P01，独立审查 /root/lit，冻结提交 `82e4d3744c63ada289196be8ae8d328a8f681f84`。从该提交提取并校验 65 个项目文件后运行。环境为 Debian 13 x86-64、CPython 3.12.14。

**终审通过。** 在两次同日普查、封闭合成人口与给定抽样格点下，形状对齐、0/5 偏好、弃判和错判已能分别复核。V1 的非 0/5 峰建议以及首期平坦、次期只有边缘信号的反例均已处理。

- 重跑旧探针，年龄一致和出生队列一致的两个世界在首期仍有相同的 101 行观察值。新增末位表对非 0/5 年龄峰给出尾数 2 共 572 人、尾数 3 共 252 人，尾数 0 和 5 各 412 人，窗口总人口 4120；Whipple 为 100，同龄结构仍锁定。该表提供描述性频数，作者明确区分了 Myers 混合加权。首期全零时十个占比与 Whipple 都为空，判读为歧义。次期仅 23 或 62 岁增加，两例均因首期信号弱而弃判。
- 通过 `echo.py grid` 重新生成整套实验，4 个输出文件与发布证据逐字节相同。独立从逐例表重分组得到 792 例、69,696 条原始年龄记录。单一机制 396 例中双期判读 227，错 3；三次均为五年间隔与 0.65 抽样。单期基线判读 312、错 180。混合机制 396 例中同龄／队列／歧义分别为 135／91／170，没有强制指定正确类别。固定判据在给定种子上的覆盖率与条件误判率可重现，无法据此估计现实普查的错误概率。

从项目根目录依次运行 `python -B reviews/literature-probe.py .`、`python -B reviews/literature-final-probe.py`、`python -B -m unittest -q`。全部独立断言和 10 项作者回归通过。未验真实个人年龄或年鉴微观材料。[原始输出](literature-final-output.txt) · [新增探针](literature-final-probe.py)

年鉴指标的 23–62 周岁及末位口径、IUSSP 对跨期一致性与外部历史信息的依赖，与本次实测范围相符。现实年龄汇总只能近似对齐出生年。[UNSD](https://unstats.un.org/unsd/demographic/products/dyb/dyb2016/notes/notes03a.pdf) · [IUSSP](https://demographicestimation.iussp.org/content/general-assessment-age-and-sex-data) · [Myers](https://search.r-project.org/CRAN/refmans/popstudy/html/Myers.html)
