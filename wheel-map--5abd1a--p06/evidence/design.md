# WheelMap · 20261201-5abd1a · P06

负责人为批次 P06 实现代理。WheelMap 面向在 CI 或离线机房整理 wheelhouse 的 Python 发布工程师。输入是一组准备共同安装的本地构件，输出是逐包校验结果、发生冲突的安装位置和具有来源的文件清单。任何步骤都无需导入包、执行脚本或安装到环境中。

## 需求与参照

于 2026-12-01 查阅下列问题和文档。pip 用户在隔离环境中先后安装 jwt 与 PyJWT，记录了同一 exceptions.py 被覆盖、可用异常类随安装顺序改变。用户用 pip show 和文件内容比对追踪原因。我们的推断是，预先把候选 wheel 的归档路径映射到同一目标目录，能在安装前给发布人员两个可检查的来源。该案例只支持具体工作流，不说明普遍发生率。[pip #4625](https://github.com/pypa/pip/issues/4625)

| 已查看的参照 | 对照能力 | 本项目的选择 |
| --- | --- | --- |
| [PyPA wheel 格式规范](https://packaging.python.org/en/latest/specifications/binary-distribution-format/) | 根目录按 Root-Is-Purelib 展开，.data 按 scheme 展开，历史签名文件有特殊规则 | 分别保留原始路径、scheme 和映射后的目标 |
| [wheel unpack 命令文档及错误示例](https://wheel.readthedocs.io/en/latest/reference/wheel_unpack.html) | 逐文件核验 RECORD 内容与大小 | 流式核验，错误携带 wheel 与成员，跨包比较基于实际内容 |
| [PyPA installer 源对象 API 文档](https://installer.pypa.io/en/stable/api/sources/) 与 [目标 API 文档](https://installer.pypa.io/en/stable/api/destinations/) | 安装前检查清单、以 scheme 确定目标目录 | 用明确的虚拟目标布局覆盖验证环境，与真正安装解耦 |

阅读公开文档和 issue，无第三方源码、数据或安装包收录于本项目。

## 核心验证与立项

两个难点是从 UTF-8 CSV 清单核对归档字节，以及在根目录、.data 子树与公共前缀之间识别映射后的路径重合。在不同平台上纯 Python 和扩展库的位置可能不同，首版明确使用一个可配置的 POSIX 虚拟环境布局。验收要求为真实 wheel 验证成功、可再生样例能区分不同与相同字节共占、错误构件不能使其余输入的报告丢失、JSON 能重开与查询。与历史交互作品和同期工程方向的区别在于 wheel 内容及安装路径的双重溯源。

V0 的失败条件是本地可获得的真实 wheel 清单无法独立解析、缺少摘要或还原出的哈希不符。运行 `python evidence/probe.py`，在本机 Python 的 ensurepip 中取到 pip 25.0.1 的 438 行，437 个带摘要成员均通过，自指行为空；归档 SHA-256 与 Root-Is-Purelib 见 [原始输出](v0.txt)。该探针一次读入一个文件，正式工具需流式读入，并检验缺项、重复、异常输入与目标路径重合。
