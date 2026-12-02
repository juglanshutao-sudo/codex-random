# P09 Window Courier 1.1.0 · V3 最终独立系统评审

**Verdict: pass。** 本次重新执行完整 CLI、独立 wire/字节模型、全部 148 个研究子集、持久化编辑与重开、缩减及证书核验、错误边界与隔离安装，未发现需要作者修正的实质问题。`one_minimal` 的实际保证与声明一致：固定原输入、完整配置、精确错误输出，在“删除一个完整网络干预并恢复 clean policy”的邻域内成立；不宣称全局最小。真实未决邻居保持 `unknown`。

Reviewer identity：`/root/review_systems`（GPT-6 Astra Pro 独立评审代理）；role：`ordinary`；`implementation_participation=false`。我未参与实现，未修改产品、作者证据、旧审查报告、共享索引或 Git，仅创建本次 `systems-v3*` 材料。原 V1 初审完成通过是历史事实，但其当时新生成的 raw 日志因环境丢失而不可取得。旧 `systems-v1` 历史说明原样保留；本报告所有当前执行计数均来自新落盘证据，不声称恢复旧 raw。

## 精确版本与执行范围

| 字段 | 本次独立核对结果 |
| --- | --- |
| reviewed_commit | `e5d1f53f4497c15384729409c86830cf6f62b050` |
| reviewed_tree | `c4c9bf8d36298139cec3aa679d4f6da58d073f1e` |
| canonical reviewed_source_sha256 | `345a815d281d6c82681544c273e0416c0916c9bab8ccab66e68ac051d8f968f4` |
| canonical 文件数 | 789；排除仅 `project.json`、`docs/owner-report.md`、`docs/iterations.md`、`docs/reviews/**` |
| 源绑定检查 | 开始时逐文件与工作区比对；结束时重新通过批次 `source_manifest.py` 从固定 Git 对象核算；均无不匹配 |
| 环境 | Linux 6.18.64 x86_64 / glibc 2.41；Python 3.12.16 |
| 新命令执行 UTC | `2026-12-02T14:35:36.165108+00:00` 至 `2026-12-02T14:39:48.267092+00:00` |
| 新执行计数 | 237 条子进程命令，91 条记录断言；另对每个子集逐项核对 wire、输出与时间，不把这些内部比较重复计入 91 |
| 退出码分布 | 0：98；2：11；3：108；4：10；5：10。全部与每条记录的 expected_exit_code 相等 |
| 既有测试 | 本次真实运行 35 tests，3.473 s，OK；只作为独立检查之外的回归证据 |

命令日志包含逐条 argv、cwd、开始/结束 UTC、耗时、实际与预期退出码、完整 stdout/stderr 及各自 SHA-256，见 [commands.jsonl](systems-v3-evidence/commands.jsonl)。两个源绑定证据为 [source-binding.json](systems-v3-evidence/source-binding.json) 与 [four-project-final-binding.json](systems-v3-evidence/four-project-final-binding.json)。运行副本从被冻结源的逐文件哈希清单复制；安装后核对 import 路径确实来自独立安装目标。临时 code、installed 和构建缓存已清理，保留实际输入、输出、原始日志及独立脚本。

实际阅读了批次 REVIEW、P09 brief、原审查说明、README、完整 owner-report/iterations、研究设计与冻结实验协议、用户手册、全部核心实现及测试。重点代码为 `config.py`、`wire.py`、`protocol.py`、`simulation.py`、`faults.py`、`bundle.py`、`oracle.py`、`witness.py`、`reduction.py`、`reduction_verify.py`、CLI 和 render。`protocol.py`、`wire.py`、`config.py`、`oracle.py`、`bundle.py` 与已保存的 V1 基础提交 `a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c` 字节相同；兼容性仍通过新运行确认。

## 先看实际图，再读解释

在阅读本轮作者视觉辩护前，实际打开了 `evidence/recovery/demo/preview.png` 与 `evidence/v3/workflow/reduction-preview.png`。初读记录见 [blind-visual-notes.txt](systems-v3-evidence/blind-visual-notes.txt)：协议图明确标出 tick 与 event order，DATA、ACK、丢失可辨；缩减图直接对照原输入、原错误输出和缩减后输出，错误位置 4 清楚。作者流程图显示的初始选择是编辑后的 5 项，因此没有误读为另一项 6 干预实验。局部删除邻域和不宣称 global 的范围可见，无裁切。

本次还实际生成并打开 [reduction-preview.png](systems-v3-evidence/run/reduction-preview.png)：数据来自本次 6→1 的保存结果，显示 7 actual simulations、源与错误字节对照、6 个原始 guard 的 wire address / DATA hex / occurrence / copy delays，以及最终删去 d000001 得到 pass。图的选择数、字节、邻居与实际证书逐项一致。这些是程序渲染产物，不是浏览器截图。新观察另存 [final-visual-notes.txt](systems-v3-evidence/final-visual-notes.txt)。

## 独立模型和真实端到端使用

评审自写 [independent_model.py](systems-v3-evidence/independent_model.py)，不导入任何产品模块，也没有拿产品 `oracle.ok` 或作者研究脚本作为真值。模型自行使用 struct/zlib 编解码完整 wire 和 CRC；使用按 tick 分组的三个 FIFO 队列（arrival、expiration、timer）执行发送窗口、有限地址 ACK、接收缓冲和 FIN；产品使用 heap/endpoint 对象。参考模型逐个比较实际 wire 字节及 occurrence、决策向量、交付字节/偏移、完成与排空状态、处理事件数和时间。

随机信道主流程使用原创 93 字节输入 `(i*i+17*i)%256`，M=4、W=2、chunk=3、seed=9231224，配置 20% DATA loss、20% ACK loss、30% duplicate、10% corrupt。实际 8 次序号回绕，93 字节完整相同；SHA-256 为 `abfb114eefb42f06ad30c86e35dbd862f68e6a2dbc18718635fc29fc814c1cf2`。随机信道不由参考模型复制 RNG：独立检查直接对原文件逐字节、交付流与 wire/CRC 验证，随后独立新进程 verify 外部 original、strict replay、重复同 seed、inspect、SVG 导出。两次重跑的四个核心产物完整相同。

还实际覆盖下列基础边界，详细命令在 core 日志和对应 `run/` 子目录：

| 场景 | 实际结果与独立依据 |
| --- | --- |
| 有限 epoch 的精确容量 | M=2、epoch_bits=1、W=1、chunk=1；3 DATA+FIN 恰好占 4 个地址成功；4 DATA+FIN 超容量退出 2，发送与输出前拒绝，未复用地址 |
| 末 ACK / FIN 同时丢失 | 丢最后 DATA 的第一次 ACK、第一次 FIN 和第一次 FIN ACK；3 次 FIN 传输后精确恢复 `abc`，完成 tick=18；完整 wire/时间匹配独立模型 |
| TTL 等号与越界 | lifetime=5；delay=5 到达，delay=6 在 tick=5 过期；同 tick 到达事件先于 expiration；独立模型一致 |
| 始终超过 TTL | max_time=25，退出 3，time_limit；不能导出为完整字节失败见证，witness-export 退出 2 |
| 空输入 | FIN-only 正确完成；成功运行不能导出为字节失败见证 |
| 输入错误与输出保护 | W 超 M/2、中途非法 flip_byte、已有输出路径均退出 2；未创建非法输出，原文件/证书未改写 |
| 不安全旧 DATA/ACK 对照 | seq-only 产生两个精确错误；保持同一故障脚本改 epoch 对照后恢复原字节；失败 bundle strict replay 仍逐文件相同并正确返回 3 |

## 干预确实绑定 wire bytes + occurrence

我构造了一个可导出失败的独立 12 字节场景，含必要旧帧、一个可删的前置重复包和一个后置 DATA 干预。原来的 d000008 指向 tx8 的 DATA；编辑保存禁用 d000003，再由新进程重开运行后，该 DATA 移至 **tx7**。选中的干预仍落在同一完整 wire 字节 `57430101000000000003000180f42abbda`、wire occurrence 1 上。

同时真实运行了故意保留原 tx8 编号的朴素删法：新 tx8 已经是 ACK，wire 为 `574301030000000000030000a895e3a0`。因此这不是只看 guard 源码的推断，实际证明 tx 位移存在，当前选择器没有把 DATA 干预施到 ACK。完整证据是 [retarget-proof.json](systems-v3-evidence/retarget-proof.json)，输入为 `inputs/retarget-prefix.json` 与 `inputs/naive-retained-tx.json`；编辑保存产物、前后 bundle 均保留。

在代码中，guard key 包含完整 wire（含 payload、CRC）及相同字节串出现次数，原 dNNNNNN 只保留来源标识。原始 clean 决策保留其 label；未选择/新出现的 wire occurrence 使用绑定 clean copy policy。selected 但不出现的 guard 记入 unmatched，不按原 tx 重新定位。unsafe 同字节 ACK 跨回绕只有可观察 occurrence 可区分，文档没有声称隐藏逻辑帧对应。

## 148 子集：完整错误输出与失效分类

四组实验的全部子集都由新进程 `witness-run` 实际执行；我先用独立模型预测，再核对实际完整决策、输出、交付、状态、匹配 guard 和 unmatched。148 个完整输入文件保存在 `inputs/subsets/`。各候选完整 wire 决策和观察结果在四个 `*-subsets.jsonl`；逐候选临时 bundle 比较成功后移除，未假装这些临时目录仍存在。聚合见 [subset-summary.json](systems-v3-evidence/subset-summary.json)。

| 初始实验 | 实跑子集 | pass | target_failure | different_failure | unknown |
| --- | ---: | ---: | ---: | ---: | ---: |
| 交付的旧 DATA，6 干预 | 64 | 32 | 32 | 0 | 0 |
| 交付的旧 ACK，6 干预 | 64 | 48 | 16 | 0 | 0 |
| max_time=50 的 ACK，2 干预 | 4 | 2 | 1 | 0 | 1 |
| 评审原创双错误，4 干预 | 16 | 4 | 4 | 8 | 0 |

DATA 的完整目标错误输出是 `000102030005060708090a0b`，SHA-256 `39b13013ed9f06e74a7428cd7690ec2879312322f8818f64da49250d9c28d891`。ACK 是 `0001020308050a0b`，SHA-256 `bfa38f1d3d811f11deb1dcab32e190096eee299815c01783b12863f8e4308836`；其中较早缓冲的 05 没有被错误省略。两者完整精确目标在缩减后保持。

原创双错误输入为 `(17+37*i)%256` 的 12 字节，两项延迟重复分别造成位置 4 和 5 的替换，另加两项过期噪声。只保留第一项错误时，failure_class、首个 mismatch=4、expected_byte=165、actual_byte=17 与目标完全相同，但第二个错误字节消失，完整错误输出不同。实际被分类为 **different_failure**，没有错误接受为目标。这检验了“只保持失败类别/首差异”的不足；完整 SHA-256 和长度确实参加目标判定。

bounded ACK 的 selected=[d000009] 是实际未知邻居：恢复字节已经等于原始 12 字节，接收完成 tick=43、发送完成 tick=44，但 max_time=50 时尚有未处理的计时事件，termination=time_limit、quiescence_tick=null。模型和产品都给出 `unknown`。因此没有把这个候选算作 pass，也没有把有未知项的有限子集表宣称为全局最小证明。

## 缩减、保存重开与独立证书重执行

实际流程包含 `witness-export → witness-edit --disable → 保存 → 新进程 witness-run → strict replay → reduce → verify-reduction --witness`，并 inspect/render 保存的 best。导出的 JSON 携带真实原输入、完整 manifest/config、原始 decisions、clean policy、精确 target 和 selected。编辑仅变 selected，immutable binding 保持相同；编辑命令并不冒称已经执行。

| 实验 | 初始→保留 | reducer 实际 simulations | 新 verifier 结论 |
| --- | --- | ---: | --- |
| DATA6 | 6→1，d000001 | 7 | one_minimal；最终删一项为 pass |
| ACK6 | 6→2，d000003/d000009 | 12 | one_minimal；两个最终邻居均 pass |
| bounded ACK2 | 2→2 | 5 | unknown；integrity_verified=true，one_minimal_verified=false |
| 原创双错误4 | 4→2，d000001/d000002 | 7 | one_minimal；两个邻居均 different_failure |
| 手工编辑后的 DATA5 | 5→1 | 7 | one_minimal；新进程持久化链完整 |

每个最终邻居又用评审模型核算；表中完整证书及 fresh verification 输出见 [reduction-results.json](systems-v3-evidence/reduction-results.json)。产品 verifier 的实现与 search 分开，不调用缩减搜索或接受保存 verdict 作为真值，而是重放 baseline、逐个重执行证书声明的候选、比较四文件和 stats 指纹、检查最终邻域覆盖。它仍复用产品协议实现，因此本报告另有无产品导入的参考模型，不把“独立 verifier 入口”夸大成第二套协议实现。

搜索预算 0/1/2 分别严格用了 0/1/2 次模拟，均 unknown；证书中未实际建立失败时不生成 best。DATA 预算恰好 7 成功。对完成证书给 verifier 仅 6 次预算，实际重执行 6 次后退出 5，`integrity_verified=false`、`one_minimal_verified=false`。empty selection 已知成功时 witness-run 退出 3，reduce 返回 not_target 且无 best，核验同样 not_target。未知和非目标没有被当作目标接受。

所有完成证书均 `global_minimum_claimed=false`。小输入完整枚举恰好得到 DATA 最小数量 1、ACK 与双错误最小数量 2，是这些固定表内的额外观察，不将一般算法升级为全局最小承诺。实现不搜索更短输入、改变配置、缩短延迟、删单个复制或其他邻域；这与本轮冻结研究协议一致。

## 重算哈希与篡改边界

我实际执行以下输入/证书变更，保存原始伪造输入和 stderr；退出均与预期一致：

| 变更 | 行为 |
| --- | --- |
| 改 source / Config / target，未更新 immutable binding | witness-run 退出 2；无输出 |
| 将精确 target 的 recovered_sha256 改掉并重新计算 binding | 原始运行重新执行后退出 4；无输出 |
| 改 baseline DATA payload，重算合法 CRC 与 binding | strict baseline 比较实际 sender wire 后退出 4；无输出 |
| 删除最终邻居、伪造候选 wire fingerprint、写 global_minimum_claimed=true | verify-reduction 均退出 4 |
| bounded unknown 证书改成 one_minimal | fresh verifier 重新遇到未知邻居，退出 4 |
| 改 best/recovered.bin，连 manifest 哈希和对应证书 fingerprint 一起重算 | fresh verifier 比较真实重执行结果，退出 4 |
| 外部 --witness 的 selection 与证书保存的 selection 不同 | 退出 4；外部锚包含编辑后的选择 |
| 只改变 witness JSON 空白并正确更新 certificate.witness_sha256 | 使用原语义外部锚仍重新执行通过，退出 0 |
| 改普通 replay 的有效 CRC wire 或追加 decision，并重算外层 manifest 哈希 | strict replay 均退出 4；未输出新 bundle |

这证明内层真实重执行不是只验证外层哈希。也明确它不提供来源认证：哈希不是签名，把原始实验连同所有证据整体替换为另一套自洽实验，无法只凭内部哈希辨别，必须保留独立 witness/source 锚。纯空白变化可以被重新绑定和重执行接受，属于有据的语义边界，不作为篡改认证保证。

## 安装使用、命令复现和原始材料

真实运行 `pip install --no-build-isolation --no-deps --no-cache-dir --target ... code`，生成安装版本 1.1.0。随后从产品源码目录之外用安装后的 console entrypoint 执行 simulate、编辑保存、新进程重开、失败 strict replay、reduce 和带外部 witness 的 verify-reduction；正确输入逐字节相同，缩减证明重执行成功。安装阶段 8 条命令原始输出见 [install.log](systems-v3-evidence/install.log) 与命令总账。安装/构建源码副本的删除是明确清理，不是证据缺失：安装命令、路径来源检查、wheel 哈希和实际保存 bundle 仍可核查。

四阶段独立驱动器为 [recheck.py](systems-v3-evidence/recheck.py)，完整日志分别是 [core.log](systems-v3-evidence/core.log)、[matrix.log](systems-v3-evidence/matrix.log)、[certificates.log](systems-v3-evidence/certificates.log)、[install.log](systems-v3-evidence/install.log)。[summary.json](systems-v3-evidence/summary.json) 与 [assertions.jsonl](systems-v3-evidence/assertions.jsonl) 给出本次实际计数。[evidence-files.json](systems-v3-evidence/evidence-files.json) 列出稳定证据相对路径、字节数和 SHA-256。

从固定提交的项目代码可直接重开保留的见证，例如在项目目录运行以下命令，输出必须使用全新路径：

```bash
python -B -m window_courier witness-run docs/reviews/systems-v3-evidence/run/data6.witness.json --output /tmp/p09-review-fresh-data --json
python -B -m window_courier verify-reduction docs/reviews/systems-v3-evidence/run/data6-reduced --witness docs/reviews/systems-v3-evidence/run/data6.witness.json --json
python -B -m window_courier verify-reduction docs/reviews/systems-v3-evidence/run/bounded-ack2-reduced --witness docs/reviews/systems-v3-evidence/run/bounded-ack2.witness.json --json
```

上述三条按序预期退出 0、0、5。完整驱动器的四阶段应在新的 review 证据工作副本中顺序执行；已有证据目录故意使用 fresh-path 保护，不能在原日志上反复覆盖。237 条命令的逐项确切 argv/cwd/退出和原输出均在总账，人工命令示例不冒充额外已运行计数。

## Findings 与范围结论

本轮 `findings=[]`：未发现 Critical、Important 或其他需要修复的产品缺陷；P09 原初审也无待关闭的编号 finding。没有为凑数创造问题。已有真实预算 unknown 是正确保守行为，不是把坏功能作为限制放过。

通过范围是冻结源码的离散事件有限窗口协议模拟与固定实验缩减工具。接收端只从 wire 收到数据，没有原文件/hash/绝对序号隐式输入；有限 epoch 不复用，FIN 占用一个标识。工具并未承诺互联网传输部署、多会话抗重放、任意消息模型下的形式化正确性，或对所有输入/预算做穷举证明。参考模型也限定为可复验的小规模确定性脚本和固定 guard；随机场景用外部真实字节核对。搜索缓存完整候选，源码/事件/干预计数上限不等同总 RAM 或墙钟时间配额。上述范围在代码与手册中明确，与本轮完成的实验不矛盾。

收尾还在同一固定提交上重算 P10/P11/P12 canonical source：分别仍是 `8a207bf19f62859907a38a7948f522075de287a1ed9b63a75416dcb200b22b3b`、`05d4fa15246998846917de8431d31f6d2223954e10b789334015f3a7dd6f34b1`、`fe03a035b7409c354c44ad326a4e97bd72e8fd1e772630c6d3202c56650487b3`，逐文件工作区无不匹配。仅做源绑定复核，沿用它们已经完成并保存的独立最终审查，不重复无关测试，也不改写旧报告。
