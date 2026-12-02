# 自主研发实验室 · 批次 20261202-3eeb2655

16/16 项通过研发验收。其中探索项目 4 项，具备独立工作流需求依据的项目 5 项。逐项目记录在下表。[按类型浏览](index.md) · [全仓作品目录](../../catalog/README.md) · [选题比较](discovery.md)

## 先体验三件作品

- **盐议会**　先玩六潮，再在结算页调动一名盐工，比较一次行动如何改变两区收益。[游戏与开局方法](../../../projects/salt-council--3eeb--p09/)
- **苇管图谱**　听第九小节的长音，在其余声部进出时跟踪风箱，随后打开风压图。[乐章 WAV](../../../projects/reed-organ--3eeb--p11/audio/intake.wav) · [风压谱](../../../projects/reed-organ--3eeb--p11/audio/atlas.svg)
- **时钟筛**　运行 twins 查看两种真实时钟如何生成完全相同的时间戳，再看端点异常何时改变方法排名。[命令与结果](../../../projects/clock-sieve--3eeb--p03/README.md)

## 十六个槽位

各项目独立目录包含源码、启动方法、参照、适用范围及验证记录。“版本”绑定被核验的实现。后续补录的评审与汇总另随交付提交保存。网页作品从本机 HTTP 入口体验，直接在 GitHub 查看 HTML 文件会显示源码。

|槽位与源码|类别|核心体验与验收证据|状态／版本|独立评审|
|---|---|---|---|---|
|[P01 纪录停时](../../../projects/record-stop--3eeb--p01/)|工程研究|在 12 名候选中，只看是否破纪录，检验接受并列的收益。独立重算 126 个精确分数、90,000 个联合胜负。 [核对](../../../projects/record-stop--3eeb--p01/evidence/summary.json)|研发验收通过 [`e3e2beb`](https://github.com/juglanshutao-sudo/codex-random/commit/e3e2beb)|[p06、p07、p08](../../../projects/record-stop--3eeb--p01/reviews/)|
|[P02 带噪罗盘](../../../projects/noisy-compass--3eeb--p02/)|工程研究|同样预算下比较有噪搜索。49,152 个试次记录。块噪声下名义 90% 区间只覆盖 831/1024。 [核对](../../../projects/noisy-compass--3eeb--p02/evidence/hypotheses.json)|研发验收通过 [`e3e2beb`](https://github.com/juglanshutao-sudo/codex-random/commit/e3e2beb)|[p01、p04、p11、p14](../../../projects/noisy-compass--3eeb--p02/reviews/)|
|[P03 时钟筛](../../../projects/clock-sieve--3eeb--p03/)|工程研究|从单向时间戳估计频偏，并构造两种不同真值、600 对完全相同的观测。480 条模拟与独立 LP 求解器对账。 [核对](../../../projects/clock-sieve--3eeb--p03/evidence/endpoint-stress.csv)|研发验收通过 [`e3e2beb`](https://github.com/juglanshutao-sudo/codex-random/commit/e3e2beb)|[p02、p11、p13](../../../projects/clock-sieve--3eeb--p03/reviews/)|
|[P04 货架影子](../../../projects/shelf-shadow--3eeb--p04/)|工程研究|量化售罄后的不可见需求。230,400 个模拟日。两个模型可有同一组销量而日均损失相差 297 件。 [核对](../../../projects/shelf-shadow--3eeb--p04/evidence/s1/summary.json)|研发验收通过 [`bbc1ba3`](https://github.com/juglanshutao-sudo/codex-random/commit/bbc1ba3)|[p03、p05、p12](../../../projects/shelf-shadow--3eeb--p04/reviews/)|
|[P05 分场八分尺](../../../projects/scene-eighths--3eeb--p05/)|实用软件|从 Fountain 草稿生成按八分之一页计的工单和逐行稿面。正式样稿 8 场，本档 3 页正文，官方 PDF 4 页。 [核对](../../../projects/scene-eighths--3eeb--p05/examples/tide-breakdown/strips.csv)|研发验收通过 [`bbc1ba3`](https://github.com/juglanshutao-sudo/codex-random/commit/bbc1ba3)|[p06](../../../projects/scene-eighths--3eeb--p05/reviews/)|
|[P06 复数见证](../../../projects/plural-witness--3eeb--p06/)|实用软件|在 gettext 数量表达式中找出触发某个词形的 n。7,119 次 C 求值比对，生产样本中证明一个槽位全域不可达。 [核对](../../../projects/plural-witness--3eeb--p06/evidence/final-tests.log)|研发验收通过 [`ccad9ae`](https://github.com/juglanshutao-sudo/codex-random/commit/ccad9ae)|[p04](../../../projects/plural-witness--3eeb--p06/reviews/)|
|[P07 轮包择验](../../../projects/wheel-tags--3eeb--p07/)|实用软件|盘点离线 Python 轮包能否服务四种目标。真实 pip 逐格复核，9 个命中和 3 个空缺均相符。 [核对](../../../projects/wheel-tags--3eeb--p07/evidence/pip-parity.json)|研发验收通过 [`2c92cba`](https://github.com/juglanshutao-sudo/codex-random/commit/2c92cba)|[p08](../../../projects/wheel-tags--3eeb--p07/reviews/)|
|[P08 环点账簿](../../../projects/loop-ledger--3eeb--p08/)|创作工具|改写 WAVE 乐器循环并回听。独立读回根音与区间，3 轮试听的 PCM 与原样本逐字节一致。 [核对](../../../projects/loop-ledger--3eeb--p08/evidence/readback.json)|研发验收通过 [`0eb0268`](https://github.com/juglanshutao-sudo/codex-random/commit/0eb0268)|[p07](../../../projects/loop-ledger--3eeb--p08/reviews/)|
|[P09 盐议会](../../../projects/salt-council--3eeb--p09/)|游戏|六潮秘密派工后，试调一名盐工，看四区多数与连堤奖励怎样变化。可回放完整胜局和败局。 [核对](../../../projects/salt-council--3eeb--p09/evidence/final-replay.png)|研发验收通过 [`988800f`](https://github.com/juglanshutao-sudo/codex-random/commit/988800f)|[p10](../../../projects/salt-council--3eeb--p09/reviews/)|
|[P10 镜句小谱](../../../projects/mirror-verse--3eeb--p10/)|艺术|两首原创镜诗、四个读本。点选一句追踪其在镜面中的位置，区分同形词在原诗中的不同格。 [核对](../../../projects/mirror-verse--3eeb--p10/evidence/final-fold-mobile.png)|研发验收通过 [`988800f`](https://github.com/juglanshutao-sudo/codex-random/commit/988800f)|[p09](../../../projects/mirror-verse--3eeb--p10/reviews/)|
|[P11 苇管图谱](../../../projects/reed-organ--3eeb--p11/)|艺术|共享风箱驱动四部原创乐章。136 音，约 47.75 秒。可单听四管、看风压并打开 MusicXML。 [核对](../../../projects/reed-organ--3eeb--p11/audio/atlas.svg)|研发验收通过 [`3d1945a`](https://github.com/juglanshutao-sudo/codex-random/commit/3d1945a)|[p08](../../../projects/reed-organ--3eeb--p11/reviews/)|
|[P12 针路编译器](../../../projects/stitch-graph--3eeb--p12/)|创作工具|把带色线网编成可读、可播放、可导出的针序。771 个小图用独立最短路核验，白鹭工单 369 次落针。 [核对](../../../projects/stitch-graph--3eeb--p12/examples/shorebird-job/pattern.dst)|研发验收通过 [`157eca4`](https://github.com/juglanshutao-sudo/codex-random/commit/157eca4)|[p13](../../../projects/stitch-graph--3eeb--p12/reviews/)|
|[P13 差分合唱](../../../projects/delta-choir--3eeb--p13/)|基础系统|逐笔回放多重集连接，更正时撤回旧行。以 SQLite 和全量重算对照，400 笔随机事务，并检查中断恢复。 [核对](../../../projects/delta-choir--3eeb--p13/evidence/comparison.csv)|研发验收通过 [`2c92cba`](https://github.com/juglanshutao-sudo/codex-random/commit/2c92cba)|[p12](../../../projects/delta-choir--3eeb--p13/reviews/)|
|[P14 灯渡](../../../projects/lantern-ferry--3eeb--p14/)|游戏|在两岸光量、潮汐载重和限时下渡人。5 条教学航线与 36 张潮签均经独立模型验解，可导出航谱。 [核对](../../../projects/lantern-ferry--3eeb--p14/evidence/atlas/replay.png)|研发验收通过 [`246f34c`](https://github.com/juglanshutao-sudo/codex-random/commit/246f34c)|[p11](../../../projects/lantern-ferry--3eeb--p14/reviews/)|
|[P15 小字解码室](../../../projects/ledger-ctc--3eeb--p15/)|机器学习|从 WAV 学习五种音符的帧级分类，CTC 解码输出候选和逐帧对齐。独立种子正常 40/40 整句正确，强失谐只对 5/40，放行的 8 句中有 7 句读错。 [核对](../../../projects/ledger-ctc--3eeb--p15/evidence/held-out.json)|研发验收通过 [`94b8230e`](https://github.com/juglanshutao-sudo/codex-random/commit/94b8230eaa4528d0cb0bf48dbf09b41ea44c1fc4)|[p16、reaudit15](../../../projects/ledger-ctc--3eeb--p15/reviews/)|
|[P16 辫词档案](../../../projects/braid-group--3eeb--p16/)|基础系统|用自由群映像判定辫词等价。有限置换可为不等给出短证书。20 次交叉样例的 47,548 字节证书缩至 424 字节，独立审计穷举 5,461 个三股辫词。 [核对](../../../projects/braid-group--3eeb--p16/evidence/compact-demo.txt)|研发验收通过 [`f94e99ad`](https://github.com/juglanshutao-sudo/codex-random/commit/f94e99ad13ba84e8f3f0014ac650e28b9b78d40a)|[p14、reaudit16](../../../projects/braid-group--3eeb--p16/reviews/)|

## 五项需求的外部依据

- P05 分场八分尺，剧组筹备人员从Fountain剧本生成逐场页长工单。[工作流来源 1](https://support.studiobinder.com/en/articles/2983176-how-are-pages-calculated-on-stripboards) · [工作流来源 2](https://kb.finaldraft.com/hc/en-us/articles/15573818336148-Can-Final-Draft-report-on-eighths-of-pages)
- P06 复数见证，本地化维护者定位复数词形规则与条目缺口。[工作流来源 1](https://github.com/vslavik/poedit/issues/930)
- P07 轮包择验，发布维护者检查离线Python轮包能否覆盖目标解释器。[工作流来源 1](https://pip.pypa.io/en/stable/user_guide/#installing-from-local-packages)
- P08 环点账簿，采样制作者检查或改写WAVE乐器循环标记。[工作流来源 1](https://mbsi.org/plaintextjournal/volume-69-no-1-january-february-2023/) · [工作流来源 2](https://storage.korg.com/korgms/support/Sample_Builder/Sample_Builder_OM_E.pdf)
- P12 针路编译器，刺绣设计者将线段图转换成分色针路与跳针清单。[工作流来源 1](https://inkstitch.org/tutorials/autoroute_unicorn/) · [工作流来源 2](https://docs.wilcom.com/embroiderystudio/26/en/OnlineHelp/Modifying/functions/Digitize_stitches.htm)

## 登记、团队和保存

- 从默认分支 36bfbe0 实际读取说明书 v3 正文和附录 C。曾拟选的字幕剪单映射和有限缓冲装箱，被其他团队先行登记。两者都在正式开发前更换。登记最终核验过 384 个已有机制，本批次取得序号 385–400。保留了失败登记事务的比较记录与旧装箱协议。[登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/bb33c07902e37802ce632efe10c5a0196a69b8dc) · [当前共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-3eeb2655)
- 主智能体统一写入 Git。16 位不同负责人为 /root/p01 至 /root/p16。宿主同时容纳一位主智能体和六个子任务，负责人、交叉评审和独立交付审计分波进行。四个探索项目分别独立审查问题与文献、方法、复现与反例。P02 的早期文献评审遇到配额中断，由 P11 另行阅读原文、核查成品。P15、P16 在配额中断后由 finish15、finish16 接手续作，并由 reaudit15、reaudit16 独立终审。另有 final_receipt_check 核对前十四项的版本与复验回执。主控参与了 P01 与 P03 的深化、部分核心验证和共用交付工作，未给这些项目签发独立评审。
- Linux / CPython 3.12.14。科学项目同时注明所用 NumPy/SciPy 版本。视觉项目使用 Chromium 156、Playwright 与真实桌面、窄屏视口。未进行公开部署。音频作品核验了渲染和播放器解码，物理音箱听感未经测量。DST 已独立解码，尚未试绣。模型评估针对合成音符。时钟和销量研究使用明确列出的模拟条件。
- 使用独立开发和整合工作树。只推本批文件及由最新默认分支全部元数据重建的公共索引。首次阶段整合后全仓目录共 347 条，第二次阶段整合时共 496 条。两次均检查了合并前的全部项目路径仍在目录中。[阶段整合提交](https://github.com/juglanshutao-sudo/codex-random/commit/e2100e786acc7d4d877a61daf56224d379ad00ed) · [批次分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/batch-20261202-3eeb2655)

## 从干净源码复验

按各目录 README 准备依赖。整批复验使用 Python 3.12.14、Node 24.22.3、GCC 14.2.0、libsndfile、NumPy 2.3.5、SciPy 1.17.0、packaging 26.3、NetworkX 3.5、pyembroidery 1.5.1、Playwright 1.62.0 和 Chromium 156.0.8078.79。下列命令在仓库根目录执行，逐项目从 Git 提取到临时目录，避免覆盖已有样本。仅核一项可加 --slot 及槽位数字。

~~~sh
python _lab/batches/20261202-3eeb2655/verify.py --browser --report /tmp/3eeb-verification.json
~~~


从提交 [`3df881250a6c`](https://github.com/juglanshutao-sudo/codex-random/commit/3df881250a6c9a11537d3e4db022e7a43f8ddfb7) 提取十六份干净项目目录，45 组检查全部以 0 退出。P09、P10、P12、P14 均执行实际浏览器流程。记录列出每条命令、输出节选和被测目录的完整 Git 树哈希。[整批逐项复验收据](verification.json)

各槽位的实际合入提交、被测提交、项目目录树和入口见[共同登记记录](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-3eeb2655)。
