# P01 独立复现与反例

批次 `20261202-2ead8e54c8`，项目 `reversal-ledger--2ead--p01`。2026-12-03，评审任务 `/root/research_repro`，Linux CPython 3.12.14。评审者独立执行项目入口和对照，仅维护本审查记录。

## 初审文件 SHA-256

- `ledger.py` — `f8971cba1deddf3e0b771916fcc4279ab987cd236c89a94c107f3f588b640452`
- `campaign.py` — `0d43bfea8d71ad257c1e800b30cf2b20f2fb5da8a9e83edc845ee6381c7aaf0f`
- `stages/v0_spike.py` — `acd87aac4c5d863d5671175c31f6b40f06dde7d0655c949d4d38d8064c0c1f7a`

## 原版复现

在项目目录执行以下命令，将产物写入新建的临时目录。V0 JSON、实测模式结果和四种实验各自的逐格结果及汇总均与仓内证据逐字节一致。原版 5 项测试通过。

```sh
out=$(mktemp -d)
python3 -B stages/v0_spike.py > "$out/v0.json"
cmp evidence/v0.json "$out/v0.json"
python3 -B ledger.py examples/observed.json --output "$out/observed.json"
cmp evidence/observed.json "$out/observed.json"
python3 -B campaign.py "$out/v1" > "$out/summary.json"
diff -qr evidence/v1 "$out/v1"
python3 -B -m unittest -v
```

附加对照使用网格 −7、−2、4、17。以阈值对的字典顺序给六个单元依次赋权 1/3 至 6/3。独立枚举全部 256 条四步驱动，对每个继电元直接应用阈值并保留中间区间状态。六个反演权重和 1,024 个预测值全都匹配。

## 反例及影响

输入 `{"grid":[0,1],"weights":[],"paths":{"x":[0,1]}}` 与把唯一单元的质量显式写成 0 应当等价。原版执行 `python3 -B ledger.py case.json` 退出 1，报 `AttributeError: 'float' object has no attribute 'denominator'`。空集合的整数求和令基线均值成为浮点数，模型无法导出。已向 P01 负责人提交，建议为精确加法提供有理数零初值，并对两个等价输入逐项比较。原版的四组固定数据得到复现，正常输入域存在上述缺口。

## 修正后独立复验

- `ledger.py` — `f6f74edd7b1865915d5a4a6f455baa96d4c971c5b9fe0e5cb80f4eb1619b84c3`
- `test_ledger.py` — `a6d0cf75f6db52c924851ae1aeaf456fc238b6864dad44c9596a21597e6ce84a`

原反例重跑退出 0。将质量列表改为 `[[0,1,0]]` 后，两种写法的完整 JSON 相等。执行六项单元测试全部通过，四组固定实验与原版证据逐字节相同。

新增的 `--nonnegative` 另用前向枚举检查。取网格 −3、0、2、8，枚举六个非负整数质量之和为 3 的全部 56 种分配。按字典序每隔 11 项取一组，共六组，分别删除五个非边界尾和之一。对每个残表，在 56 种分配中筛出满足原始磁化读数的所有分配，直接统计六个质量和驱动 [8,0,2,−3,0,8,2,0,0] 九个时刻的上下界。30 个独立案例共 450 个区间都与 CLI 两端相符。零饱和无观测给出全零区间，零饱和冲突观测给出不可行，多处缺失给出不支持多缺失的状态。复现与反例责任通过，本核对的区间证据限于上述有限样本。

另按新增 README 入口执行 `python3 -B ledger.py examples/one-hole.json --nonnegative`，与 `evidence/v3/one-hole.json` 逐字节相等。缺失尾和 (1,2) 的可行区间为 [0,0]，末步磁化区间为 [2,2]。
