# P11 Merge Lexicon 独立使用评审

评审者为本批独立代理 `/root/engineering`，未参与实现。2026-12-02 在 Linux x86_64、CPython 3.12.14 上从 `git archive 828de918efbddf094ed85e8a78c4c9fe55ed9947` 解出项目到私有目录。最终通过版本为 `16ec4eaf468693827c4d9acaef5b731f136804d7`，下方保留首轮发现及复验。

## 从语料到新进程

在项目目录运行以下命令，输出文件写在临时目录。11 项测试通过。新训练的海港模型与分发模型字节相同，重新读取留出集得到的完整曲线与分发 JSON 逐字段相同。七条记录共 129 字节，编码为 82 个 token，37 条规则在留出样本中发生了替换。希腊语 κύμα 用了 8 个 token。

```sh
python3 -B -m unittest discover -v
python3 -B merge_lexicon.py train /tmp/stock-model.json examples/train.txt --merges 64
cmp /tmp/stock-model.json evidence/model.json
python3 -B merge_lexicon.py audit /tmp/stock-model.json examples/heldout.jsonl --curve
python3 -B benchmark.py
```

独立用例用以下字节构造（Python 表达式）。两份训练文件各 88、81 字节。按 `--merges 30 --min-count 2` 训练，得到 23 条规则。分别启动 `train`、`encode`、`decode`、`explain`，每步重开模型，解码结果与 39 字节原文件逐字节相同。

```python
first = ('café 前橋 שלום\n' * 4).encode()
second = ('naïve e\u0301 前橋\tשלום\n' * 3).encode()
probe = '前橋\tשלום\r\ncafé café\u00a0e\u0301🦦'.encode() + b'\xff\x00'
```

独立算法把所有重复词显式展开，用每轮的相邻对总数和 ID 字典序选择合并，按位置从左向右替换。逐条核对了 23 条规则的操作数、命中数、替换数。随后用逐规则扫描在新文件上独立算出以下 17 个 ID，与 CLI 完全一致。首条规则为 `137,141`，计数 7/7。探针 SHA-256 为 `b2d8b454caed5ab65c776cea976a8804a069632d096dbfd5d240addba7748561`。

```text
267 9 266 13 10 271 32 271 194 160 277 240 159 166 166 255 0
```

逐 token 验证了 hex、半开区间连续性和 lineage 的内部切分边界。无效 UTF-8 的 255、NUL 及 CRLF 均可复原。把 ID 文件改为 `[true]` 后，decode 返回 2，错误明确指出需要词表内整数，原有输出文件保留。三组基准的 ID 与边界均一致；重新测得逐规则扫描耗时除以当前编码耗时的中位数比值为 2.38、34.15、9.88。计时受到主机负载影响。

## 工作流依据、边界与修正

重新核读 Hugging Face 的带权五词例子及前三条规则，符合材料对手算 BPE、应用规则的说明。这里的可持久化字节词表、计数、字节区间使学生能用自己语料检查合并树。七条留出数据支持本次逐样本对比；无法据此估算不同语言的普遍分词成本。允许任意字节；ASCII 空白策略、全量训练和内存装载限制了与生产分词器的可比性。[Hugging Face 教程](https://huggingface.co/learn/llm-course/chapter6/5)

首轮发现为 README 材料段声称“本项目适用仓库许可条款”，但该提交根目录没有 LICENSE，根 README 也没有相应条款。P11 负责人应明确可查的许可状态，以免接收者误判再分发条件。复验对上述两提交执行 `git diff --stat … -- merge-lexicon--3bac--p11`，仅 README 一行变动。已核实新文说明本目录未单独声明软件许可证，标明自编材料与课程来源。问题关闭，CLI、模型与审计证据继续适用于最终提交。
