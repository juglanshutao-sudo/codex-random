# 署名迁移簿 · Byline Roll

给 Git 发布说明维护者的 mailmap 变更审阅工具。一份新规则可能把两台电脑的账号合并给同一个人，也可能把共用邮箱拆回两位作者。把两份规则分别套在同一批提交上，即可查看每个署名的计数、旧署名到新署名的去向，以及能用 Git 打开的见证提交。

## 运行实例

需要 Python 3.8+、Git 2.29+ 和本地仓库的对象。无需安装 Python 软件包。下面命令在项目目录中运行。

```sh
python -B demo.py
```

示例会在临时目录建立 **7 枚真实提交**。作者身份数量前后都是 4，但有 6 枚提交改变署名。Rin 的两个账号合并成一个；Field Team 的三枚提交分别归给 Mira（2）和 Sol（1）。完整 [终端输出](evidence/demo.txt) 与 [结构化报告](evidence/demo.json) 可直接打开。

要用 Git 查看见证，保留一次示例仓库。目标路径须尚未存在。

```sh
python -B examples/make_repo.py /tmp/byline-release-example
python -B run.py --repo /tmp/byline-release-example --rev r1..r2 \
  --before examples/before.mailmap --after examples/after.mailmap
git -C /tmp/byline-release-example show -s --format='%H %an <%ae>' 531bea4756e48994169664b037c6de32ca36fd09
```

## 审阅自己的发布范围

例如在变更分支工作区中取出上一版本的规则，保留待审规则。若旧版本从未使用 mailmap，可用一个空文件作为基线。两个文件路径均相对于命令的调用目录。

```sh
git -C /path/to/repo show v1:.mailmap > before.mailmap
python -B run.py --repo /path/to/repo --rev v1..v2 \
  --before before.mailmap --after /path/to/repo/.mailmap --json > attribution.json
python -m json.tool attribution.json
```

默认范围为 HEAD 及其所有祖先；`A..B` 使用 Git 的可达性差集。每个 commit 的 author 投一票，含合并提交。committer、trailer 合著者和分支之外的对象不计。未命中映射的署名保留 Git 返回的姓名及地址。身份相等采用 Git 输出的完整字符串，相同姓名下的两个不同邮箱各自计数。

- **counts** 记录每个规范身份的旧、新和净提交数。不同身份对调提交可能使所有净数都为零。
- **flows** 记录所有非空的「旧身份 → 新身份」和计数，包括保留原身份的提交。每条流的 witness 是其中字典序最小的完整对象 ID，不依赖日志输出顺序。
- **merges / splits** 按新身份是否接收多个旧身份、旧身份是否流向多个新身份定义。同一身份可以同时参与合并和拆分；单独改名也是迁移，但各只有一端时两者都不计。
- **maps_sha256** 记录本次实际读入的两份规则的字节摘要，便于核对文件版本。原始提交及被审目录中的规则都只读。

空范围生成零提交报告。找不到仓库、修订或映射文件返回退出码 2 和 stderr，修正参数可直接重跑。映射语法交由本机 Git 解释；Git 可以忽略个别格式错误的行。工具要求映射返回的署名可按 UTF-8 解码，分析结果只覆盖本地可见的历史（浅克隆相应受限）。

## 依据和验证

LLVM 与 NumPy 在实际版本库中用 mailmap 修正署名和短日志中的重复贡献者。Git 文档把 shortlog 的直接用途列为按作者分组的发布公告。本工具把两份归属结果连接到同一批 commit，方便维护者复核单条规则的影响。[LLVM](https://github.com/llvm/llvm-project/blob/main/.mailmap) · [NumPy](https://github.com/numpy/numpy/blob/main/.mailmap) · [git shortlog](https://git-scm.com/docs/git-shortlog)

Git 的官方测试在批量输入里同时覆盖命中和未命中；格式手册给出共用邮箱的带姓名匹配，命令手册指出显式映射文件会与工作区规则叠加。这三点落实为原始身份去重、两份规则各自在独立于被审仓库的环境解释，以及共用邮箱/污染配置测试。两个规则轮流覆盖同一临时空仓库的 .mailmap，每次启动新的 Git 进程。[Git t4203](https://github.com/git/git/blob/master/t/t4203-mailmap.sh) · [映射格式](https://git-scm.com/docs/gitmailmap) · [check-mailmap](https://git-scm.com/docs/git-check-mailmap)

```sh
python -B evidence/probe.py
python -B -m unittest discover -s tests -v
```

V0 复现附加规则串入旧归属的问题，并验证隔离环境的确切输出。V1 建立真实标签范围、批量映射、流量聚合、文本/JSON 及失败后重试。集成测试用 git shortlog -se 核对两侧边际计数，并用 git show 核实每股流的见证。当前版本在内存读取日志；大仓库的峰值内存及规则变更时的完整历史复查仍待进一步验证。[预研](evidence/design.md) · [探针输出](evidence/v0.txt) · [V1 测试](evidence/v1-tests.txt)

项目编号 20261202-4870ed28-P05，C 类，负责人 /root/p05。
