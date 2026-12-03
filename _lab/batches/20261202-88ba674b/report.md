# 20261202-88ba674b · 作品与交付记录

本批有 16 个独立项目。16/16 项已完成 V0 至 V3，独立终验通过，已合入主分支并逐项回读。研究项目 P01–P04 各设文献、方法、复现三项独立责任。P05–P08 的需求依据来自馆藏知识库、气象探空与行星和海洋数据处理流程；P12 的依据来自漫画出版社和职业字师的交稿要求。[逐项立项、需求出处与三个参照](briefs.json) · [主索引](../../catalog/README.md)

## 先体验哪一项

- **想试玩**。打开 P09 的游戏，用空格或触屏先录飞人放手，再录搭档伸手。先看一遍自己的失手，把其中一轨提前半拍试试。
- **想听**。打开 P11 的合奏样品，再到工作台独听竹弦，拖过北向比较短弧和长弧的差异。P13 的试听则适合直接听一次纯律音差落在某个声部的瞬间。
- **想复算**。P03 单条命令可重建两种硬币串的精确胜率；P08 自带两个公开 NetCDF 文件，可重算 100 dbar 温差；P15 可以直接打印一页指挥卡。

| 槽位 | 源码与分类 | 可以做什么 | 研发状态 | 展示、运行、评审、源码版本 |
|---|---|---|---|---|
| P01 | [Angle Bin Spacings · 量角刻度的误报率](../../../angle-bin-spacings--88ba674b--p01/) · 工程科研 | 粗刻度让连续零模型误报；对固定校准表可直接计算并列处理的真实误报概率。 | V3 · 研发与独立复验通过 | [演示](../../../angle-bin-spacings--88ba674b--p01/evidence/main.png) · [运行](../../../angle-bin-spacings--88ba674b--p01/README.md) · [文献](reviews/P01-literature.md) · [方法](reviews/P01-methods.md) · [复现](reviews/P01-replication.md) · `77296ca` |
| P02 | [Lattice Area Shift · 移动点格的面积误差](../../../lattice-area-shift--88ba674b--p02/) · 工程科研 | 点格与薄条之间的方位干涉可以改变面积估计的方差方向。 | V3 · 研发与独立复验通过 | [演示](../../../lattice-area-shift--88ba674b--p02/evidence/precision.png) · [运行](../../../lattice-area-shift--88ba674b--p02/README.md) · [文献](reviews/P02-literature.md) · [方法](reviews/P02-methods.md) · [复现](reviews/P02-replication.md) · `6f0d666` |
| P03 | [Pattern Race Odds · 重叠硬币串的胜率](../../../pattern-race-odds--88ba674b--p03/) · 工程科研 | 在同一串抛币中，两种图案谁先出现及什么时候分出结果均可精确计算。 | V3 · 研发与独立复验通过 | [演示](../../../pattern-race-odds--88ba674b--p03/data/matrices.md) · [运行](../../../pattern-race-odds--88ba674b--p03/README.md) · [文献](reviews/P03-literature.md) · [方法](reviews/P03-methods.md) · [复现](reviews/P03-replication.md) · `77296ca` |
| P04 | [Leading Digit Pairs · 连续幂的首位转移](../../../leading-digit-pairs--88ba674b--p04/) · 工程科研 | 比较幂序列相邻首位与同频重排，反求一个指定首位串的全部起始有效数区间。 | V3 · 研发与独立复验通过 | [演示](../../../leading-digit-pairs--88ba674b--p04/data/classroom.png) · [运行](../../../leading-digit-pairs--88ba674b--p04/README.md) · [文献](reviews/P04-literature.md) · [方法](reviews/P04-methods.md) · [复现](reviews/P04-replication.md) · `d176b2f` |
| P05 | [期刊移动墙对账](../../../serial-wall--88ba674b--p05/) · 实用软件 | 把两个 KBART 包的访问覆盖差异追到指定日期、期刊和源行。 | V3 · 研发与独立复验通过 | [演示](../../../serial-wall--88ba674b--p05/samples/scenario-report/intervals.tsv) · [运行](../../../serial-wall--88ba674b--p05/README.md) · [产品](reviews/P05-product.md) · `aad07fd` |
| P06 | [探空对流层顶复核](../../../sonde-ceiling--88ba674b--p06/) · 实用软件 | 在探空原始高度与规则网格上寻找首个符合递减率条件的对流层顶，返回反证层。 | V3 · 研发与独立复验通过 | [演示](../../../sonde-ceiling--88ba674b--p06/evidence/2026-native.tsv) · [运行](../../../sonde-ceiling--88ba674b--p06/README.md) · [产品](reviews/P06-product.md) · `d10fef5` |
| P07 | [行星档案字段取样](../../../orbital-fieldcut--88ba674b--p07/) · 实用软件 | 从 PDS4 嵌套字段提取标量，用原始字节、摘要和重提取核查归档。 | V3 · 研发与独立复验通过 | [演示](../../../orbital-fieldcut--88ba674b--p07/sample/last-corners/values.csv) · [运行](../../../orbital-fieldcut--88ba674b--p07/README.md) · [产品](reviews/P07-product.md) · `277475a` |
| P08 | [浮标等压剖面对照](../../../float-isobars--88ba674b--p08/) · 实用软件 | 对同一 Argo 浮标两期等压温盐值做差，追查原始层号，并比较质控门槛的后果。 | V3 · 研发与独立复验通过 | [演示](../../../float-isobars--88ba674b--p08/evidence/gap-policy.tsv) · [运行](../../../float-isobars--88ba674b--p08/README.md) · [产品](reviews/P08-product.md) · `363878f` |
| P09 | [最后一接 · The Last Catch](../../../last-catch--88ba674b--p09/) · 完整游戏 | 分开录制飞人与接手的动作，再把两轨放在一起演四幕空中飞人。 | V3 · 研发与独立复验通过 | [演示](../../../last-catch--88ba674b--p09/evidence/performance.mp4) · [运行](../../../last-catch--88ba674b--p09/README.md) · [产品](reviews/P09-product.md) · `65ba885c` |
| P10 | [失落的字幕卡 · Intertitle Splicer](../../../intertitle-splicer--88ba674b--p10/) · 完整游戏 | 比对默片前后镜头与档案原页，恢复或补写字幕，并输出有署名的样片。 | V3 · 研发与独立复验通过 | [演示](../../../intertitle-splicer--88ba674b--p10/sample/roof.webm) · [运行](../../../intertitle-splicer--88ba674b--p10/README.md) · [产品](reviews/P10-product.md) · `baf05c2a` |
| P11 | [檐下风弦 · Eave Strings](../../../eave-strings--88ba674b--p11/) · 视觉与交互 | 绘制风力与风向，合成四组弦的泛音交替，独听并保存自己的风谱。 | V3 · 研发与独立复验通过 | [演示](../../../eave-strings--88ba674b--p11/samples/through-draft.wav) · [运行](../../../eave-strings--88ba674b--p11/README.md) · [产品](reviews/P11-product.md) · `1b5fba72` |
| P12 | [对白落位 · Balloon Blocking Room](../../../balloon-blocking-room--88ba674b--p12/) · 创作工具 | 给三格漫画安排对白、尾尖与读序，定位遮住字或脸的气泡，导出 SVG 字层。 | V3 · 研发与独立复验通过 | [演示](../../../balloon-blocking-room--88ba674b--p12/samples/coast-proof.png) · [运行](../../../balloon-blocking-room--88ba674b--p12/README.md) · [产品](reviews/P12-product.md) · `3ebdb191` |
| P13 | [回不到原调的合唱](../../../comma-pump-choir--88ba674b--p13/) · 基础系统 | 用精确频率比查出各声部无法同时满足的要求，逐案试听由哪一声部承担音差。 | V3 · 研发与独立复验通过 | [演示](../../../comma-pump-choir--88ba674b--p13/examples/choices/L008-T.wav) · [运行](../../../comma-pump-choir--88ba674b--p13/README.md) · [产品](reviews/P13-product.md) · `94846a83` |
| P14 | [令牌在哪里长回来](../../../privilege-ring--88ba674b--p14/) · 基础系统 | 为同一令牌环初态找到最快恢复、有限的最慢调度或能永久拖延的闭环。 | V3 · 研发与独立复验通过 | [演示](../../../privilege-ring--88ba674b--p14/evidence/one-start.txt) · [运行](../../../privilege-ring--88ba674b--p14/README.md) · [产品](reviews/P14-product.md) · `23b70246` |
| P15 | [四人两绳的分数舞台](../../../tangle-fraction-stage--88ba674b--p15/) · 基础系统 | 从两绳的分数生成盲发指挥卡，让四位持绳者通过旋转与换位回到零态。 | V3 · 研发与独立复验通过 | [演示](../../../tangle-fraction-stage--88ba674b--p15/examples/dance.pdf) · [运行](../../../tangle-fraction-stage--88ba674b--p15/README.md) · [产品](reviews/P15-product.md) · `1a479e77` |
| P16 | [不能拆散的展墙](../../../consecutive-gallery--88ba674b--p16/) · 基础系统 | 为有连续陈列约束的展品计数、按编号选挂法，并展示冲突卡与撤卡见证。 | V3 · 研发与独立复验通过 | [演示](../../../consecutive-gallery--88ba674b--p16/evidence/lesson.txt) · [运行](../../../consecutive-gallery--88ba674b--p16/README.md) · [产品](reviews/P16-product.md) · `3bf83193` |

四件浏览器作品另有[图像入口](play.html)，可在本地从仓库目录开启 HTTP 服务后进入。全部 16 个项目的本地链接、媒体、PDF 与运行入口另经[打包巡检](package-check.md)。

## 本地运行

P09–P12 在各自项目目录运行 `python -m http.server 8000 --bind 127.0.0.1`，打开 `http://127.0.0.1:8000/`。浏览器游戏和工具可从本机使用。其他各项在对应 README 内给出依赖、完整命令、数据来源和预期输出。使用 Git 检出后可以重播样品及重新导出。GitHub 文件页可以查看截图和源码，音视频或 PDF 也可下载。

## 团队与证据

主智能体采用 create_batch 模式，只对本批负责。实际并发上限为七个活动角色，含主智能体；16 位负责人分别是 /root/p01 到 /root/p16。前期分工与登记取舍见[启动记录](START.md)。普通项目由 review_tools、visual_review、review_systems 分领域独评，研究项目由 literature、methods、replication 分别负责独立核查。桌面与手机尺寸、实物数据、音频信号、纸卡和算法反例按作品分别验证。报告中的“独立”指评审独立于作者。工具驱动的浏览器操作、数值与波形测量不代表真人课堂或用户研究。

- 本批最初共同登记事务为 ca8c01d、dfb3d83、c734732，状态更新包含 2cb989a3。开发分支为 `lab/20261202-88ba674b`，主分支为 `main`。[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-88ba674b)
- 源头说明书为 v4.1，文件 blob 为 `dcbebc77acdb76aee25c3ddecd55c4c16fb619ad`。环境与设计参照见[启动记录](START.md)，复核工具见[远端对应关系检测脚本](verify_delivery.py)。
- 研究边界包括固定刻度和校准表、指定格距与几何、有限字长及指定进制；详见对应研究协议。P06 观测存在缺层，P07 样品来自公开格式测试档，P08 附一台浮标的两期记录。声音项目未进行实体耳机听感评测，教学项目缺真人课堂试验。各项目分别说明这些边界对其结论的影响。


## 已核实的远端交付

16 份规范元数据均为 V3。研究组 4 项各有 3 份独立报告，另外 12 项各有 1 份，共 24 份。P05–P08 与 P12 共 5 项有可定位的真实工作流需求出处。选择先试玩 P09、先试听 P11、先复算 P03 的理由见页首。

| 核对点 | GitHub 版本或结果 |
|---|---|
| 冻结的批次源码与终审 | [`42abb09a7712`](https://github.com/juglanshutao-sudo/codex-random/commit/42abb09a7712e896e5f4a82123bfd5facd38f3fa) |
| 正式整合前的主分支 | [`376db8ca8432`](https://github.com/juglanshutao-sudo/codex-random/commit/376db8ca8432457f87bcbf10026c2342e86f2e89) |
| 已回读的主分支整合 | [`aaf65853e201`](https://github.com/juglanshutao-sudo/codex-random/commit/aaf65853e2017a06c74f98e3f6e32c0d32cd5d14) |
| 已回读的共同登记交付 | [`c9ac572a6485`](https://github.com/juglanshutao-sudo/codex-random/commit/c9ac572a6485d989aa8862c416cfffb8942737c3) |
| 统一索引 | 1,375 → 1,391。保留原有 1,375 项的全部字段，新增本批 16 项。 |

各项目在整合提交中的目录树与批次分支的交付版本逐项一致。经 GitHub 接口读回的项目元数据、README 与共同登记记录，再与本地预期的 Git 对象逐一比对。源码版本、展示文件及其 blob 可从[逐项回执](receipt.json)复核。工作区内可重跑：

```sh
git fetch origin main lab/coordination lab/20261202-88ba674b
python -B _lab/batches/20261202-88ba674b/verify_delivery.py --source MAIN --coordination REG --catalog
```

将 `MAIN` 和 `REG` 分别替换为表中的主分支整合提交和共同登记交付提交。核验原始批次时使用表中固定提交，即使仓库后续有新成果也可复查。
