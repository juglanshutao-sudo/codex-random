# 主智能体复核记录

以下跑在从相应 Git 提交单独解出的项目根目录。它们是集成复核；独立评审各自另存有任务身份、代码提交和原始复核输出的报告。

| 槽位 | 被测提交 | 命令与观察 |
|---|---|---|
| P01 | 31626ce | Python（项目依赖环境）-B -m unittest discover -s tests -q，11 项通过。 |
| P02 | 99a2949 | python3 -B -m unittest discover -s tests -q，9 项通过；实际运行示例命令解析 1898-11-10 National Tribune METS，得到 8 个版位、32 个文件引用，导出 HTML 可查。 |
| P03 | 3e89b39 | python3 -B -m unittest -q，12 项通过；python3 -B spike/probe.py 复核 5,305 帧的 PCM 指纹及被改动的右声道第 17 本地帧。 |
| P05 | 05b2726 | python3 -B -m unittest -q，12 项通过；python3 -B verify.py 核对 105,968 条记录、15,328 个完整分组并重演 43 条求值轨迹。打开检查了 evidence/atlas.png。 |
| P06 | 05b2726 | python3 -B -m unittest -q，11 项通过；python3 -B oracle.py 穷举 2-of-4，并核对 126 组有限总体比较。 |
| P07 | d79daac | python3 -B -m unittest -q，7 项通过；python3 -B spike.py 核验 834 个可行域界值，0 项不合。打开检查了 results/identification.png。 |
| P08 | cba65ac | python3 -B -m unittest -q，12 项通过，覆盖同优先级边界及官方优先级表。 |

共同的 Linux / CPython 环境和启动条件见 start.md。最终复验单独绑定修订后的代码版。

## 定版逐项复跑

从各自已提交的定版源码分别解包，再由主智能体通过项目公开的测试入口执行。14 个 Python 项目共通过 210 项单元测试，跳过 0 项。两个 Node 项目均完成自己的路线与存档检查。独立评审另行复核实际文件、浏览器页面、实验数据、干预样例和回归问题。

| 槽位 | 定版 | 复现命令 | 结果 |
|---|---|---|---|
| P01 | `74cdc0425f` | `python -B -m unittest discover -s tests -q` | 16 项通过 |
| P02 | `a1759b8ef3` | `python3 -B -m unittest discover -s tests -q` | 10 项通过 |
| P03 | `107343ab14` | `python3 -B -m unittest -q` | 21 项通过 |
| P04 | `74cdc0425f` | `python3 -B -m unittest discover -s tests -q` | 16 项通过 |
| P05 | `5063aac6d3` | `python3 -B -m unittest -q` | 17 项通过 |
| P06 | `5063aac6d3` | `python3 -B -m unittest -q` | 14 项通过 |
| P07 | `5063aac6d3` | `python3 -B -m unittest -q` | 8 项通过 |
| P08 | `5063aac6d3` | `python3 -B -m unittest -q` | 14 项通过 |
| P09 | `fdb75151ff` | `node tests/game.cjs` | 两名替角、六种场景和同提示本换角重演均通过 |
| P10 | `3661efbbc1` | `python3 -B -m unittest -q` | 10 项通过 |
| P11 | `a91f127e88` | `python3 -B -m unittest discover -s tests -q` | 20 项通过 |
| P12 | `ccdc06c520` | `node src/test-engine.js` | 48 条路线往返、存档与对读均通过 |
| P13 | `ccdc06c520` | `python3 -B -m unittest -q` | 25 项通过 |
| P14 | `ccdc06c520` | `python3 -B -m unittest -q` | 14 项通过 |
| P15 | `22c1f5187d` | `python3 -B -m unittest discover -s tests -q` | 10 项通过 |
| P16 | `ae4e06cddb` | `python3 -B -m unittest -q` | 15 项通过 |
