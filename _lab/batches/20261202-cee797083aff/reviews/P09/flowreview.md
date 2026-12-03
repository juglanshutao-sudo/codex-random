# P09 异常分枝簿 · 独立实操审查

作者 `/root/p09`，普通独立审查人 `/root/flowreview`（非 Dot，未参与制作）。冻结提交 `3dbcffed5ad30571b2226c963e495fc96e1690bf`，目录 `exception-bough--cee797--p09`。审查对象为 brief.json、README.md、bough.py、checks/native.py、checks/verify.py、示例输入/结果和 v1-comparison.json。按 brief 的动作和验收，以原生 except* 检验原始叶归并、异 ID 同消息、同级处理器不捕获新抛异常、逐条余树。

## 独立运行

- `python -B bough.py examples/batch.json | cmp - examples/batch.trace.json` 完全相同。3.12.14 的 `PYTHONDONTWRITEBYTECODE=1 python -B checks/verify.py` 及 `/usr/bin/python3.13 -B checks/verify.py`（CPython 3.13.5）均得 442/442 精确轨迹，883 步，简化队列仅 93/442 末端树匹配。
- 单独构造 5 个规则，超过所附原生四槽对照器。输入根 r 的子项按顺序为 KeyError a、同名 r 内的 ValueError b 与 FileNotFoundError c、TypeError d、RuntimeError e；每个消息均为 same。将规则依次设为 LookupError 抛新 RuntimeError n、ValueError 原样重抛、OSError 原样重抛、TypeError 吞、RuntimeError 吞。通过 `python -B bough.py -` 与 `/usr/bin/python3.13 -B bough.py -` 送入同一 JSON。在 3.12 另用手写五个连续的原生 except* 子句执行，用对象身份读回。三者末端结构一致，即匿名根的孩子依次为 n 与 r(r(b,c))，最后规则仅吞掉 e。六个叶的归属分别为 replaced、reraised、reraised、swallowed、swallowed、raised_new。将新叶 ID 改成 a，标准输入入口退出 2，路径精确到 `$.handlers[0].exception.id`。

## 发现及复验要求

**README 的 Python 3.11 兼容口径混淆了“可执行”和原生异常形状等价。** `bough.py` 的 `analyze` 对只剩一个新异常时直接取该叶；官方 3.11 语言参考明确该改动始自 3.11.4。3.11.0–3.11.3 应与此单叶结果相差一层。最小预期可由 `checks/verify.py --case new_bypasses_sibling` 或原始叶 ValueError，经唯一处理器以 RuntimeError 替换后观察。本机实测 3.12.14、3.13.5；老补丁版本的差异根据官方说明认定，没有把文档当作旧解释器实跑。由作者在用户入口写明兼容界限，或做版本化输出，并用此最小输入说明支持版本的目标形状。[Python 3.11 语言参考](https://docs.python.org/3.11/reference/compound_stmts.html#except-star)

固定类、普通 ExceptionGroup、bare raise 以及具 ID 普通叶的结构语义在本轮样本通过。四槽校验器的上限已公开；显式 raise e、更改 traceback、定制 derive 属于范围外。