# 本批作品目录

按用途选择项目。命令从对应项目目录运行。网页作品启动本地服务后，打开 README 指定的地址。也可查看[批次报告与推荐](report.md)。

## 艺术与交互

- **P10 [镜句小谱](../../../projects/mirror-verse--3eeb--p10/)** · 研发验收通过。编译回文词素/行序的镜面对读，以对应索引揭示双叙事。
  - 运行 `python3 -m http.server 3000` · [样本或演示](../../../projects/mirror-verse--3eeb--p10/index.html) · [独立评审](../../../projects/mirror-verse--3eeb--p10/reviews/)
- **P11 [苇管图谱](../../../projects/reed-organ--3eeb--p11/)** · 研发验收通过。声部管列与有限风箱压力互相调制，确定性离线渲染。
  - 运行 `python organ.py take` · [样本或演示](../../../projects/reed-organ--3eeb--p11/audio/intake.wav) · [独立评审](../../../projects/reed-organ--3eeb--p11/reviews/)

## 游戏

- **P09 [盐议会](../../../projects/salt-council--3eeb--p09/)** · 研发验收通过。同时落子、区际多数和盐潮变价构成有限赛季。
  - 运行 `python3 -m http.server 3000` · [样本或演示](../../../projects/salt-council--3eeb--p09/index.html) · [独立评审](../../../projects/salt-council--3eeb--p09/reviews/)
- **P14 [灯渡](../../../projects/lantern-ferry--3eeb--p14/)** · 研发验收通过。两岸光源持续时间、渡船载重与等待动作耦合，可求最短安全路径。
  - 运行 `python3 -m http.server 3000` · [样本或演示](../../../projects/lantern-ferry--3eeb--p14/index.html) · [独立评审](../../../projects/lantern-ferry--3eeb--p14/reviews/)

## 实用软件

- **P05 [分场八分尺](../../../projects/scene-eighths--3eeb--p05/)** · 研发验收通过。按声明的版宽、行距和分页规则安排行块，逐场分配八分之一页并揭示取整误差。
  - 运行 `python3 scene_eighths.py examples/tide.fountain` · [样本或演示](../../../projects/scene-eighths--3eeb--p05/examples/tide-breakdown/strips.csv) · [独立评审](../../../projects/scene-eighths--3eeb--p05/reviews/)
- **P06 [复数见证](../../../projects/plural-witness--3eeb--p06/)** · 研发验收通过。解释受限gettext表达式并为索引给出数量见证。
  - 运行 `python3 plural_witness.py examples/django-pl.po --at 22 --at 111` · [样本或演示](../../../projects/plural-witness--3eeb--p06/evidence/django.json) · [独立评审](../../../projects/plural-witness--3eeb--p06/reviews/)
- **P07 [轮包择验](../../../projects/wheel-tags--3eeb--p07/)** · 研发验收通过。展开wheel压缩兼容标签并按每个目标有序标签计算最佳可用包与空缺。
  - 运行 `python wheel_tags.py capture local` · [样本或演示](../../../projects/wheel-tags--3eeb--p07/evidence/final-report.json) · [独立评审](../../../projects/wheel-tags--3eeb--p07/reviews/)

## 创作工具

- **P08 [环点账簿](../../../projects/loop-ledger--3eeb--p08/)** · 研发验收通过。解析RIFF smpl循环并保留音频与未知块，导出可核对的区间。
  - 运行 `python loop_ledger.py inspect examples/instrument.wav` · [样本或演示](../../../projects/loop-ledger--3eeb--p08/examples/audition.wav) · [独立评审](../../../projects/loop-ledger--3eeb--p08/reviews/)
- **P12 [针路编译器](../../../projects/stitch-graph--3eeb--p12/)** · 研发验收通过。按连通分量和奇顶点处理连针、重复与跳针成本。
  - 运行 `python stitch.py examples/shorebird.json my-heron --max-stitch-mm 2.5` · [样本或演示](../../../projects/stitch-graph--3eeb--p12/examples/shorebird-job/index.html) · [独立评审](../../../projects/stitch-graph--3eeb--p12/reviews/)

## 机器学习

- **P15 [小字解码室](../../../projects/ledger-ctc--3eeb--p15/)** · 研发验收通过。实际训练轻量模型区分合成音符，再按CTC折叠和前缀波束解码。
  - 运行 `python ledger.py decode examples/frame-model.json examples/repeat.wav` · [样本或演示](../../../projects/ledger-ctc--3eeb--p15/examples/repeat.decode.json) · [独立评审](../../../projects/ledger-ctc--3eeb--p15/reviews/)

## 工程与科研

- **P01 [纪录停时](../../../projects/record-stop--3eeb--p01/)** · 研发验收通过。固定观察段后比较严格新纪录、平纪录接纳、随机打散并列，在多重集排列上精确核算最优值命中率。
  - 运行 `python secretary.py --counts 3,3,3,3 --skip 4` · [样本或演示](../../../projects/record-stop--3eeb--p01/evidence/summary.json) · [独立评审](../../../projects/record-stop--3eeb--p01/reviews/)
- **P02 [带噪罗盘](../../../projects/noisy-compass--3eeb--p02/)** · 研发验收通过。误答概率错设下比较后验中位数询问与多数二分。
  - 运行 `python experiment.py --out run` · [样本或演示](../../../projects/noisy-compass--3eeb--p02/evidence/hypotheses.json) · [独立评审](../../../projects/noisy-compass--3eeb--p02/reviews/)
- **P03 [时钟筛](../../../projects/clock-sieve--3eeb--p03/)** · 研发验收通过。对照低分位包络与最小二乘并构造路径漂移反例。
  - 运行 `python clock_sieve.py fit evidence/example.csv` · [样本或演示](../../../projects/clock-sieve--3eeb--p03/evidence/study/summary.csv) · [独立评审](../../../projects/clock-sieve--3eeb--p03/reviews/)
- **P04 [货架影子](../../../projects/shelf-shadow--3eeb--p04/)** · 研发验收通过。删失泊松似然与销售均值在库存相关条件下的配对实验。
  - 运行 `python shelf.py fit examples/week.csv --demand-ceiling 12` · [样本或演示](../../../projects/shelf-shadow--3eeb--p04/evidence/week.json) · [独立评审](../../../projects/shelf-shadow--3eeb--p04/reviews/)

## 基础系统

- **P13 [差分合唱](../../../projects/delta-choir--3eeb--p13/)** · 研发验收通过。多重集带符号增量传播到等值连接和分组计数。
  - 运行 `python choir.py replay examples/festival.jsonl --base examples/festival.csv --verify` · [样本或演示](../../../projects/delta-choir--3eeb--p13/evidence/explain.txt) · [独立评审](../../../projects/delta-choir--3eeb--p13/reviews/)
- **P16 [辫词档案](../../../projects/braid-group--3eeb--p16/)** · 研发验收通过。用自由群自同构追踪生成元并给出不等见证。
  - 运行 `python braid.py verify examples/compact.json` · [样本或演示](../../../projects/braid-group--3eeb--p16/examples/compact.json) · [独立评审](../../../projects/braid-group--3eeb--p16/reviews/)

