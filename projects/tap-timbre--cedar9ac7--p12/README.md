# 叩听 · Tap Timbre

给一段敲击录音找三条可以回听的参考，再决定是否采用材质标签。叩听在本机用 2,048 个真实、人工逐击标注的事件学习地毯、陶瓷、金属和木材。它可以拒答，也可以记住标注者听完后的修正。整套命令行离线工作；恢复公开录音时需要联网。

![真实留出敲击的混淆计数和拒答取舍](evidence/held-out.png)

## 先试一次

在项目目录用 Python 3.12 建环境。运行模型使用 NumPy、SciPy 和 scikit-learn；播放可用任意 WAV 播放器。源音频恢复另需将 FFmpeg 放在 PATH。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tap.py predict demo/resonator.wav --clip audition.wav
python tap.py teach demo/resonator.wav --label metal --group synth-room
python tap.py predict demo/resonator.wav
python tap.py listen user-752adc50ed47c8001c65 --out learned.wav
```

先打开 `audition.wav` 听已定位的 275 ms，再决定教什么。这里的原创合成音是为操作演示写的阻尼振子，`metal` 是示范标注。空状态下模型给出 `unknown`，陶瓷候选的树票份额为 0.44967。加入这一条后，金属的回放树票份额为 0.93632。该测试验证同一个教例能被记住。泛化成绩取自另一次分组留出实验。[原创声样](demo/resonator.wav) · [初判](evidence/v3/demo-before.json) · [训练回执](evidence/v3/demo-receipt.json) · [重开后的预测](evidence/v3/demo-after.json)

自己的 WAV 可以是单声道或多声道，采样率 2–192 kHz、时长 35 ms 至 5 分钟。默认定位最强的一次 4 ms RMS 上升。如果整段有多次敲击，用 `predict take.wav --at 2.68` 选定事件。试听后，要修正同一击，应让 `teach` 使用相同 WAV 和 `--at`；重复提交会修改原标签。四个标签分别拼作 `carpet`、`ceramic`、`metal`、`wood`。用相同的 `--group` 记录同批采集的教例。换工作集可在子命令前写 `--state path/to/local.sqlite`。SQLite 保存个人事件特征和 275 ms 的声样，回执含旧标签、事件 ID、训练条数及前后指纹。

## 找回真实错判，亲自复听

留出实验中，2015 年 3 月 25 日的一击陶瓷被判为金属，票份额高达 0.84898。单段模式只向作者站请求这一段预览，校验解码后的 PCM SHA-256，再按随库的人工事件索引定位试听。播放器直接打开 `ceramic-error.wav`；在有音频设备与 ffplay 的系统上也可用 `listen ... --play`。

```sh
python corpus.py audio-cache --only 2015-03-25-00-42-28
python tap.py listen 2015-03-25-00-42-28@13 --cache audio-cache --out ceramic-error.wav
```

另一击玻璃 `2015-10-02-11-26-31-307@17` 以 0.77423 的票份额被接纳为金属。更换上述录音 ID 和事件 ID 可复听。事件 ID 的 `@13` 指作者逐事件表的第 13 行。每次普通预测也会给出来自三段不同录音的最近示范。它们帮助听者比较相似声音，候选类本身由树模型给出，两者有时会不同。模型用全库预测时也会遇见训练内样本。查看留出错判应以实验 CSV 的对应行为准。[逐击留出结果](evidence/v3/predictions.csv)

## 实验与边界

93 段去重的公开视频覆盖 21 个拍摄日期。作者的人工作业表中共 5,838 条事件；筛出带明确材质的 `hit` 得 2,738 条。其中 2,048 条带四个已知材质标签，690 条来自另外 12 种材质。有两个视频各自出现在两个材质栏目。事件级标签避免把整段录音中的不同材质混为一类。每一折的训练和测试日期、原录音均无交集；其他材质始终只参加测试。

每个事件按人工时刻附近的瞬态对齐，截取之前 25 ms 和之后 250 ms。36 维特征含三个时窗中的八个频带能量占比、八段衰减包络、峰均比、峰值位置、谱平坦度和谱质心。112 棵随机树依据训练侧记录拟合；材质等权，每个材质内各原录音等权。参考检索使用训练侧标准化后的特征距离。树票份额反映模型内的选择强度，没有对真实正确概率作校准。

| 同一按日期留出五折 | V1 | V3 |
|---|---:|---:|
| 四类宏平均召回，计所有首选 | 65.10% | 65.10% |
| 已知敲击中得到明确决定 | 1,536/2,048 · 75.00% | 1,067/2,048 · 52.10% |
| 明确决定中正确 | 70.38% | 78.07% |
| 其他材质中得到拒答 | 162/690 · 23.48% | 361/690 · 52.32% |

同折八段包络加 5 近邻的宏平均召回为 38.41%。V3 每段录音等权的首选平均正确率为 67.43%。V3 需要 55% 树票、至少 0.10 的票差，并将最近示范距离与训练集跨日期最近距离的 90% 分位比较；各训练日期在分位估计中等权。V3 提高了已接纳结果的正确率，同时多拒绝了 469 个已知事件。329 个其他材质事件仍会误收。一次敲击的形状、工具、场地和背景声均可干扰材质辨认。数据来自同一公开语料，日期是可获得的会话代理。没有跨设备盲测或听者研究。[V1 报表](evidence/v1/summary.json) · [V3 报表](evidence/v3/summary.json) · [日期分折](evidence/v3/folds.json)

## 复现

下载源录音以前即可重训和重作评估。下列命令在无个人教学记录的情况下读取共享特征表，运行耗时取决于 CPU。

```sh
python verify.py
python evaluate.py rerun-v3
python evaluate.py rerun-v1 --policy v1
cmp rerun-v3/predictions.csv evidence/v3/predictions.csv
```

全量重建需要 93 段录音和作者标注。脚本从约 20 GB 的官方 ZIP 用 HTTP Range 提取缺少的时间表，核对每份原表的 SHA-256，并将入选预览解码为 16 kHz 单声道再核对 PCM 摘要。若标签站点返回 503 或关闭 Range，全量重提需等待其恢复。单段试听另可直接从作者预览站取回一段 WAV，使用已随库的真实标签和时间。[媒体和页面分类索引](data/sources.csv) · [PCM 与标签摘要](data/digests.csv)

```sh
python corpus.py audio-cache
python extract.py audio-cache rebuilt.csv
cmp rebuilt.csv data/hits.csv
python v0.py audio-cache
```

冻结环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、scikit-learn 1.8.0、FFmpeg 7.1.5。不同解码器版本或浮点平台可能影响逐字节比较。可选图表脚本 `evidence/plot_results.py` 另用 Matplotlib。回执中训练前后指纹用于识别本地数据版本；对实际标签学习效果的评估应使用独立录音。

## 过程与参照

- **V0** 用整段中能量最高处的包络探索分日泛化。移除网页标签冲突的四条登记后，91 段录音 28 段猜对，宏平均召回 30.81%。随后找到了官方逐击标签，V1 改为对单次敲击训练。V0 和 V1 实验单位不同。[事前协议](PROTOCOL.md) · [V0 实测](evidence/v0.json)
- **V1** 完成定位、四材质预测、三条示范检索、拒答、试听导出、教例重标及重训回执。原分类器与输入表的哈希可定位冻结版本。[V1 代码及数据摘要](evidence/v1.sha256)
- **V2** 独立评审发现试听导出路径可能覆盖原音或教学数据库。修复后，导出先检查源、状态库及其链接别名，临时文件重开校验后替换目标。评审实测两入口、两类受保护文件、三种路径形式共 12 个组合，原文件哈希不变。[独立报告](reviews/p11.md)
- **V3** 加入按训练日期估计的距离拒答范围。独立重跑的全部逐击 CSV、分折与汇总 JSON 与作者结果逐字节相同。纯静音和持续 400 Hz 正弦均得到拒答；真实陶瓷反例的幅值减半，定位和归一化特征在本次测量中相同。[静音](evidence/v3/silence.json) · [持续音](evidence/v3/sine.json) · [增益探针](evidence/v3/gain.json) · [最终摘要](evidence/final.sha256)
- **V4** 整合评审遇到标签站点的 503，发现单段试听曾错误依赖整份 ZIP 的目录。修订后，从空缓存恢复指定陶瓷录音时仅请求一次作者预览，缓存写入一个经 SHA-256 验证的 WAV。随后导出的第 13 个事件重新解码为 16 kHz、4,400 样点。[真实请求与 PCM 摘要](evidence/preview-restore.json)
- Owens、Isola、McDermott、Torralba、Adelson、Freeman 的 *Visually Indicated Sounds* 提供可核验的真实敲击和刮擦任务。项目从 Greatest Hits 取真实行为、逐次标签与可回听示例。`data/hits.csv` 是本项目对音频裁切、归一化、变换所得的测量，并附事件标签；数据按作者标注的 CC BY 4.0 署名和许可。仓库只包含原创演示声样，真实原音在本机按需恢复。[作者项目](https://andrewowens.com/vis/) · [材质预览](https://andrewowens.com/vis/hits.html) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Agarwal、Traer、Schwartz、McDermott 的冲击声研究包含模态参数拟合与振动物体配对实验，展示了两碰撞物体同时变化带来的物性估计困难。由此设计有音高和不同衰减的合成操作样例，并把玻璃与金属的混淆作为音频反例保留。项目未复跑其 MATLAB 实验。[作者固定版本说明和数据目录](https://github.com/mcdermottLab/impact-sound-perception/tree/d632128714a8e294c180dbd899db3a79d505ca9e)
- scikit-learn 的 StratifiedGroupKFold 文档说明分层受组互斥条件约束。我们按日期分层分组，逐折断言日期和录音互斥，用原始预测呈现稀有材质和类别不平衡。实际检查了所装版本的分组器与 ExtraTreesClassifier 的接口和训练行为。[分组验证](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html) · [Extra Trees](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.ExtraTreesClassifier.html)

依赖的 NumPy、SciPy、scikit-learn 均为 BSD-3-Clause 软件，通过用户环境安装；FFmpeg/ffplay 由系统提供，其许可取决于发行版配置。随仓库的操作样例由 `demo/make.py` 使用解析振子与固定随机种子生成。试听文件已实际解码检查，本文不作人的主观辨音评分。
