# 重建账簿 · Rebuild Trace

把本地源文件制成可交付的资产包，并查清哪一处改动触发了重建。清单声明目标、输入和动作。每次发布同时保存产物及决定依据。编辑者可以先预演，发布后也可以沿 ZIP、校验清单和原始文本之间的依赖核对变更。

## 一分钟上手

在本目录运行。需要 Python 3.9+ 标准库及带符号链接和目录文件锁的本地 POSIX 文件系统。实际验证环境为 Linux x86-64、CPython 3.12.14。

```sh
work=$(mktemp -d)
python3 -B demo.py --keep "$work/run"
python3 -B rebuild.py trace reader-kit.zip -f "$work/run/editor/build.json"
python3 -m zipfile -l "$work/run/editor/dist/reader-kit.zip"
```

示例给听音站制作随设备交接的操作卡。第一轮打包 4 个产物，立即重跑复用 4 个。只重排 JSON 的空白时，规范化动作会再执行，下游两个目标都复用。将开机卡上的插孔由左改为右并恢复旧修改时间后，操作卡、校验清单和 ZIP 都重建。示例脚本打开 ZIP，核对卡片、站点数据及每个成员摘要，再比较全新目录构建的全部 4 份产物。两次 ZIP 的 SHA-256 前缀分别为 `cd1c25f4ef8f` 和 `45e4bf21742a`。[清单](example/build.json) · [本次逐项记录](evidence/editor-workflow.json)

## 写自己的清单

新建一个工作目录，放入 `build.json` 和源文件。在任意目录执行 `python3 /path/to/rebuild.py build -f /path/to/build.json`。默认目标由 `default` 指定。命令行可以选择多个目标，如 `build reader.txt station.json`，会一并构建所需依赖。产物从清单旁的 `dist/` 读取。

```json
{
  "version": 1,
  "default": ["guide.txt"],
  "rules": {
    "guide.txt": {
      "inputs": ["file:intro.txt", "file:notes.txt"],
      "action": {"op": "concat", "separator": "\n"}
    }
  }
}
```

| 动作 | 输入与输出 |
|---|---|
| `copy` | 一个文件或目标，保留原始字节。 |
| `concat` | 按输入顺序连接字节，可设 UTF-8 字符串 `separator`，默认空串。 |
| `json` | 一个 UTF-8 JSON 文档，将对象键排序，输出紧凑 UTF-8 和末尾换行。重复键及非有限数字会报错。数字采用 Python JSON 语义。 |
| `checksums` | 每个输入对应一个 `names` 成员，按成员名排序写入 SHA-256、两个空格、名称和换行。 |
| `zip` | 每个输入对应一个 `names` 成员。按名称排序，固定 ZIP 时间、Unix 模式及存储方式，使同一环境中的构建可逐字节对比。 |

源文件使用 `file:路径`，派生资产使用 `target:名称`。名称可包含目录、字母、数字、下划线、点或连字符。清单必须显式列出输入，动作只能读取这些字节。文件名重复、文件与目录重叠、引用未声明目标或构成环都会得到错误。每个清单根目录管理一个 `dist`。已有同名普通目录时，程序会提示冲突。

## 三种查询

| 命令 | 回答的问题 |
|---|---|
| `explain [目标…]` | 当前输入会触发哪些动作？只在内存里试算，能判断上游内容是否真的改变。 |
| `build [目标…]` | 把这一组目标及其依赖发布到 `dist/`，列出每条规则的执行或复用原因。 |
| `trace [目标…]` | 上一次实际发布时发生了什么？从已保存的收据读取相关依赖，即使此后源文件又变了也可查看。指定目标必须在那次选择的闭包中。 |

三条命令均支持 `--json`。收据区分上次成功发布的摘要、构建时从磁盘读到的摘要、最终输出摘要。打开 `input_changes` 能沿边对比旧值和新值，`output_change: same` 表示本节点产物等同于已有内容。例如只改站点文件的缩进，收据会显示 `target:station.json rebuilt to identical bytes`，这解释了为什么 ZIP 可以复用。没有内容与状态变化时保留上次收据。只构建指定目标时，其他已发布目标保留其最近一次结果；想获得完整最新包，应选择交付包作为目标。

## 两种真实校验

```sh
python3 -B tests/probe.py
python3 -B -m unittest discover -s tests -v
python3 -B release_check.py
```

`release_check.py` 用本工具打包它自己的当前源码、说明和样例。随后按校验清单检查 ZIP 中每个成员，解入新临时目录，用解出的 CLI 运行听音站示例，再从解出的源码重建源码包并逐字节比较。保留可交付包可运行 `python3 -B release_check.py --output /tmp/rebuild-trace-source.zip`，目标路径须尚不存在。[打包规则](release.json) · [源码交付包](evidence/rebuild-trace-source.zip) · [实测回执](evidence/release.json)

实际工作流依据、三项参照、性能测量范围和迭代见项目记录。所有 Python、示例文字、清单与验证脚本均为本项目原创；参考文献从各自网站阅读，包内未收录第三方代码或素材。类别 G，负责人 `/root/p16`，项目目录 `rebuild-trace--6e2fc8--p16`。[机制及使用边界](SEMANTICS.md) · [参照与阶段记录](evidence/development.md)
