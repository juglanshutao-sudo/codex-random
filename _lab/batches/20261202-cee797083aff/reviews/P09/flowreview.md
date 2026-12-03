# P09 异常分枝簿 · 独立实操审查

作者 `/root/p09`，普通独立审查人 `/root/flowreview`（非 Dot，未参与制作）。冻结提交 `3dbcffed5ad30571b2226c963e495fc96e1690bf`，目录 `exception-bough--cee797--p09`。审查对象为 brief.json、README.md、bough.py、checks/native.py、checks/verify.py、示例输入/结果和 v1-comparison.json。按 brief 的动作和验收，以原生 except* 检验原始叶归并、异 ID 同消息、同级处理器不捕获新抛异常、逐条余树。

## 独立运行

- `python -B bough.py examples/batch.json | cmp - examples/batch.trace.json` 完全相同。3.12.14 的 `PYTHONDONTWRITEBYTECODE=1 python -B checks/verify.py` 及 `/usr/bin/python3.13 -B checks/verify.py`（CPython 3.13.5）均得 442/442 精确轨迹，883 步，简化队列仅 93/442 末端树匹配。
- 单独构造 5 个规则，超过所附原生四槽对照器。输入根 r 的子项按顺序为 KeyError a、同名 r 内的 ValueError b 与 FileNotFoundError c、TypeError d、RuntimeError e；每个消息均为 same。将规则依次设为 LookupError 抛新 RuntimeError n、ValueError 原样重抛、OSError 原样重抛、TypeError 吞、RuntimeError 吞。通过 `python -B bough.py -` 与 `/usr/bin/python3.13 -B bough.py -` 送入同一 JSON。在 3.12 另用手写五个连续的原生 except* 子句执行，用对象身份读回。三者末端结构一致，即匿名根的孩子依次为 n 与 r(r(b,c))，最后规则仅吞掉 e。六个叶的归属分别为 replaced、reraised、reraised、swallowed、swallowed、raised_new。将新叶 ID 改成 a，标准输入入口退出 2，路径精确到 `$.handlers[0].exception.id`。

## 发现及复验要求

**README 的 Python 3.11 兼容口径混淆了“可执行”和原生异常形状等价。** `bough.py` 的 `analyze` 对只剩一个新异常时直接取该叶；官方 3.11 语言参考明确该改动始自 3.11.4。3.11.0–3.11.3 应与此单叶结果相差一层。最小预期可由 `checks/verify.py --case new_bypasses_sibling` 或原始叶 ValueError，经唯一处理器以 RuntimeError 替换后观察。本机实测 3.12.14、3.13.5；老补丁版本的差异根据官方说明认定，没有把文档当作旧解释器实跑。由作者在用户入口写明兼容界限，或做版本化输出，并用此最小输入说明支持版本的目标形状。[Python 3.11 语言参考](https://docs.python.org/3.11/reference/compound_stmts.html#except-star)

固定类、普通 ExceptionGroup、bare raise 以及具 ID 普通叶的结构语义在本轮样本通过。四槽校验器的上限已公开；显式 raise e、更改 traceback、定制 derive 属于范围外。
## V3 独立复验 · c68cb7d583548ab5f3fef77edae53fc76fc412c2

**原补丁版本问题关闭。** 独立从 README 指出的 python-build-standalone 发布取回 20230507 的 3.11.3 与 20230726 的 3.11.4 安装包，分别与上游 SHA256SUMS 相核，得到 `da50b87d1ec42b3cb577dfd22a3655e43a53150f4f98a4bfb40757c9d7839ab5`、`e26247302bc8e9083a43ce9e8dd94905b40d464745b1603041f7bc9a93c65d05`。两个只读复核均在临时解包的真实解释器中执行 `python3 -B checks/version_probe.py --check`。3.11.3 原生输出匿名组包新的 RuntimeError，产品退出 2 并说明下限 3.11.4。3.11.4 原生及 CLI 都返回裸的新叶，退出 0。未用篡改版本号或模拟器代替真实解释器。

**V3 TaskGroup 与显式抛出通过。** 同一个 `checks/verify_routes.py` 在这份 3.11.4、本机 3.12.14 和系统 3.13.5 跑出的三份 JSON，分别逐字等于 evidence/v3-<版本>.json。各自包括五个真实任务、原 442 例及新增 512 例。另写四个真实失败的 asyncio.TaskGroup 任务，依序产生 KeyError a、ValueError b、OSError c、TypeError d，消息都为 same。第一条 except* (LookupError,OSError) 抛新 RuntimeError e；第二条 except* ValueError 在两个变体中分用 `raise matched`、bare `raise`。按实物异常对象身份编码，显式版本三条传播来源为 [a,c]、[b]、[d]，裸重抛版本两条为 [a,c]、[b,d]。两种最终树与模型均相等，e.__context__ 各自均与 --explain 的 context 相同。已核验版本门槛和声明的普通 ExceptionGroup、隐式上下文范围。未发现剩余阻塞。
