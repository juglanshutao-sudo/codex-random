# 资料、出处及使用条件

1. Google LLC 的 Groove MIDI Dataset v1.0.0 在 Roland TD-11 上由鼓手跟随节拍器录制，提供原始 MIDI、速度、风格、曲目与鼓手信息和鼓件音高映射。查阅了采集协议、鼓件表和发布许可。这个资料给出了实际需求和样例：用户需要在真实演奏的时间偏移下处理相似的节拍片段。这里分析音型，训练词典的类别是项目新增的标注。上游作者是 Jon Gillick、Adam Roberts、Jesse Engel、Douglas Eck 和 David Bamman。本项目重新提取并标注所选录音的一条鼓件声部，派生的 CSV 和其中的摘录按 CC BY 4.0 提供，须保留署名并注明改动。[Groove MIDI Dataset](https://magenta.tensorflow.org/datasets/groove) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
2. scikit-learn 的分组交叉验证示例把同一主体的样本留在一侧，避免相互关联样本同时进入拟合和评价。本项目把关联单位改为基础录音片段，人工冻结 train/test，并在训练内单独留组估半径。这里只评价片段跨组泛化；没有做跨鼓手外推。文档仅作方法参照，无代码复制。[Grouped data](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data)
3. scikit-learn NearestCentroid 的欧氏距离版本以均值代表类别。采用可复查的监督式类中心，补入对数节奏坐标、等组加权、距离拒识和邻例说明。这个模型只能表达围绕中心的有限变化；多种不同结构应另设标签。文档仅用于比较，运行时无 scikit-learn 依赖。[NearestCentroid](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.NearestCentroid.html)

## 精确来源

[原始 ZIP](https://storage.googleapis.com/magentadata/datasets/groove/groove-v1.0.0-midionly.zip)，SHA-256 为 651cbc524ffb891be1a3e46d89dc82a1cecb09a57c748c7b45b844c4841dcc1e。项目免下载即可训练和预测。若需审计，可执行：

```sh
curl -fL 'https://storage.googleapis.com/magentadata/datasets/groove/groove-v1.0.0-midionly.zip' -o groove.zip
mkdir rebuilt
python3 tools/extract.py groove.zip --out rebuilt/samples.csv
cmp data/samples.csv rebuilt/samples.csv
cmp data/provenance.csv rebuilt/provenance.csv
```

在 beat 类文件中按典型结构（约 1:1、2:1 或 3:2:1）查找稳定的六间隔候选，查看具体间隔后选定每组七个起音；unknown 刻意选非上述三类的非均匀片段。公开的 data/annotations.csv 记录每个摘录的声部、该声部第一个起音的零起算索引、标签、冻结分区。标签以摘录为单位，不代表整个风格或录音。每个录音仅出现一个基础摘录。过滤指定 MIDI 音高、合并同 tick 的起音，在原始恒速轨道上用相邻 tick 差乘 quarter_us / (1000 × ppq) 转为毫秒。data/provenance.csv 保存原文件 SHA-256、原始 tick、节奏单位。data/samples.csv 的 recorded 是实测时间换算，scaled-fast 与 scaled-slow 的间隔分别乘 0.72 和 1.37，保留五位小数。

阅读上游完整的划分定义后，本项目单独冻结这 30 个基础录音的划分，用于新的片段分类任务。不得将此子集的成绩作为上游公开基准成绩。刻意筛选清晰和不规则的片段，会使分类比针对未经筛选录音更容易。单种形态的硬负例无法衡量所有未知节奏的拒识率。
