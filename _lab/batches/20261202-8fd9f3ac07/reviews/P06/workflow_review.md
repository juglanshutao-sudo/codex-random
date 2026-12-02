# P06 · 数字册页交付工作流独立评审

签署人：`/root/workflow_review`，2026-12-01 UTC。受审版本 `4db533c2cb29955ef9c1a1fca62c7ef8a15b2989`。由 `git archive` 单独解包，本人未参与原实现。实际使用 Python 3.12.14、Pillow 13.0.0 和独立模型 iiif-prezi3 3.1.1。

## 真实需求和参照

莱顿大学馆藏团队公开说明，将数字手稿的 IIIF Manifest 导入 FromThePage 来转录和翻译。Presentation 3 要求描述性语言映射的键为 BCP 47 标签或 `none`；多页书的 Cookbook 以 Manifest.items 表示物理顺序，并由各 Canvas 给出形状；转录 Cookbook 说明可用 supplementing 注释把文本关联到目标页面。这些做法直接支撑扫描清单交给下游阅读端的工作流。项目的三个原创扫描页可复验，在本轮没有向该馆或 FromThePage 发布。[馆方流程](https://lab.library.universiteitleiden.nl/working-with-data/enriching-resources/enrichment/) · [IIIF Presentation §4.4](https://iiif.io/api/presentation/3.0/#44-language-of-property-values) · [多页书](https://iiif.io/api/cookbook/recipe/0009-book-1/) · [转录](https://iiif.io/api/cookbook/recipe/0231-transcript-meta-recipe/)

## 实际操作

```sh
python -B -m unittest discover -s tests -v
PYTHONPATH=/tmp/p06-prezi python -B evidence/probe.py
PYTHONPATH=/tmp/p06-prezi python -B evidence/consumer.py
```

15 项 CLI 测试通过。消费者用临时端口从回环 HTTP 读取新建 Manifest 和图像，读出 a-recto 620×820、a-verso 700×820、b-recto 620×820，所取字节的 SHA-256 前缀依序为 `90aa22108071bc25`、`ec356c6515197074`、`7bb31e75414f79bb`。回环测试使用沙箱的临时网络能力；模型在独立的 Python 包路径内。

我在解包目录运行自写的 `PYTHONPATH=/tmp/p06-prezi python -B wf-reader.py`。它把样例改为 right-to-left，将 b-recto 的转录设为 `{"de-CH-1901":["Text A","Text B"],"none":["数字"]}` 并删除 a-recto 转录。两次都使用普通 CLI `python -B folio.py build example/review.json wf-folio-N --base-url https://archives.example.org/a/b`，然后 `python -B folio.py check wf-folio-N`，每次建包和检查的摘要逐字节相同。两份产物均经 `Manifest.model_validate`、Pillow 图像尺寸检查及逐条目标比对。

| 操作 | 下游读取页键 | 转录数量 |
|---|---|---|
| 原页序 | a-recto、a-verso、b-recto | 0、1、3 |
| 每页改为 4 − order | b-recto、a-verso、a-recto | 3、1、0 |

两份 Manifest 的 Canvas 对象列表逆序后深度全等，因此图像、Canvas、注释 ID 和目标均随永久页键稳定。静态图像与清单通过独立数据模型和 HTTP 读取；本测试没有在馆员常用的完整图形阅读器中操作翻页。

## 需修复及复审条件

**中等影响。** 另将输入 b-recto 的转录设为 `{"de-1901-1901":["Eine Probe."]}`，存为 `example/bad-language.json`。下列前两个命令皆返回 0，生成文本注释的 `body.language` 和 ID 均含重复的 variant。JavaScript 消费端拒绝此标签。RFC 5646 §2.2.5 禁止在同一语言标签内重复 variant，比较时大小写等价。[RFC 5646 §2.2.5](https://www.rfc-editor.org/rfc/rfc5646#section-2.2.5)

```sh
python -B folio.py build example/bad-language.json wf-invalid
python -B folio.py check wf-invalid
node -e 'try{console.log(Intl.getCanonicalLocales("de-1901-1901"))}catch(e){console.log(e.toString())}'
# RangeError: Invalid language tag: de-1901-1901
```

这会让生产者的自检背书一个可被阅读端语言选择器拒绝的值。请在描述及转录的共用校验中识别重复 variant，对此输入提供字段位置与失败退出码，失败建包后不留下输出目录。复审将用标签、转录和已修改的成品分别重放错误，同时保留合法 `de-CH-1901`、`none`、HTTP 图像读取和上述永久键换序。后续可用实际浏览器阅读器跑一遍跨页导航并记录可见语言和页面尺寸，检验模型验证之外的体验。
