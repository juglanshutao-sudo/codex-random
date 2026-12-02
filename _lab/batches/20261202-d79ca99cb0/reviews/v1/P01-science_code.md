# P01 · 独立方法与实现评审 B

批次 20261202-d79ca99cb0，冻结提交 `97116dd09eede742da78bb6a97c09d23a8f444c8`。目标目录 `window-tape--d79ca99cb0--p01`。环境为 x86-64 Linux 6.18.64、Node.js 24.22.3，命令从项目目录执行。判定为主实验可复现，程序接口有一项输入校验问题待复验。

## 复现与独立核查

```sh
set -o pipefail
node evidence/v0.cjs | cmp - evidence/v0.json
node verify.cjs | cmp - evidence/v1.json
sha256sum evidence/v0.json evidence/v1.json
```

两次 cmp 均一致。V0 和 V1 的 SHA-256 分别以 e6f0e3f8ebc4 和 fad34e2ecdde 开头。原验证程序重放 8,194 个分区及 570 组 DP 查询。另行实现与执行器、DP 转移都不同的逐阶段计数公式。对于段 [a,b)，阶段 i 的额外执行次数是 ceil((b−1−i)/W)。用位掩码枚举所有相邻阶段之间的切分，在 n 属于 {6,8,10,12} 的各六条成本链上比较各 K、W 对的最优值。成本来自种子 705103 的 LCG，每次取 1+((state >>> 8) % 128)。185,472 个分区与窗口组合得到的最低成本和 2,064 次实际优化调度全部相等。

三种调度收到同一预测成本，真实执行器、输入值、快照和窗口预算一致；偏移专门检验错误预测。固定 K=W=4、偏移为 0 时，等距与 DP 在连续热区、周期尖峰、均匀链上的重放项数依次为 684/416、354/312、144/144。15% 联合门槛确实失败。结果是固定链上确定性正弦调用计数。计划生成、追踪和初次正向开销在文档中有独立说明。这里没有样本外性能或运行耗时推断。

## B01 · 稀疏数组绕过成本及切点验证

在 engine.js 的 check 和 execute 中，Array.prototype.some 会跳过数组空槽。如下命令对缺少两个阶段成本的输入给出数值为 NaN 的执行报告。带空槽的切点甚至会重放同一阶段两次。

```sh
node - <<'JS'
const t = require('./engine');
const c = [8, , , 2];
console.log(t.execute(c, t.schedule(c, 2, 2, 'even'), 2));
console.log(t.execute([1, 1, 1, 1], [0, , 3], 2));
JS
```

第一次的 value、gradient 同为 NaN，terms 为 8。第二次 value 有限，gradient 为 NaN，且 trace 中阶段 3 在两个窗口出现。当前网页预设使用稠密数组，所以默认实验未受影响。建议验证每个索引，包括空槽，并在读取快照之前拒绝错误计划。复验时两次输入都应抛出说明对应字段的 RangeError，同时原 V1 数据和独立最优值继续一致。
