# P04 方法与实现独立审查

评审任务 `/root/research_m`，作者 `/root/p04`。初审提交 `f0818702796f108335857c533053dcf90e59d796`，Linux x86_64，CPython 3.12.14。`evidence/raw.csv` 的 SHA-256 为 `489862e5ffc249d3248281f8e370fee7dad5fc02ed90cdb6b225f2c7f5411af4`。

## V1 实测

在项目目录执行 `bash verify.sh`，3 项测试通过，961 对输入的路径枚举和示例保存、重放均通过。再以 `PYTHONDONTWRITEBYTECODE=1 python3 benchmark.py run > /tmp/research_m_token/raw.csv` 重跑完整 36 对实验，以 `python3 benchmark.py summary /tmp/research_m_token/raw.csv` 汇总。无错误重放。9 个等长 256 案例的峰值比与存档相同，范围 22.335–23.972，均高于事前阈值 4。4→64 反例也重现为 full 7280 B、seam 8056 B。重新测得的中位耗时比范围为 1.797–2.643，所存试次为 1.899–2.699，两个范围均体现本机该实现的时间开销。

两个方法同样返回完整双列脚本，输入/生成/校验位于计时之外，计时与分配峰值使用不同轮次；分治可选择不同的同优路径，不能将 11 个脚本不同的样本算错。切分先按短边构造前后滚动行，返回切分位置再递归，两条前沿不会在递归栈中层层持有。计时每轮交替顺序、长度族和种子均按协议展示；每种方法每输入测了一次 tracemalloc 峰值，不能据此估计进程 RSS 或置信区间。默认阈值的单次调用结论成立。

## 初审发现

正常返回时，`alignment.seam` 的嵌套递归函数 `visit` 经闭包间接引用自身，同时持有输入与输出路径。最短复验如下。

```python
import gc, weakref
from alignment import full, seam
class Words(list): pass
for fn in (full, seam):
    gc.collect()
    gc.disable()
    a, b = Words(['a']*4), Words(['b']*6)
    ref = weakref.ref(a)
    path = fn(a, b)
    del a, b, path
    print(fn.__name__, ref() is not None)
    gc.collect()
    print('after collection', ref() is not None)
    gc.enable()
```

初版 full 为 `False / False`，seam 为 `True / False`。另在关闭循环 GC 并打开 tracemalloc 后调用 40 次 `fn(Words(['a']*8),Words(['b']*512))` 丢弃返回值，seam 当前分配 1,519,976 B，显式回收后 379 B；full 对照分别约 32,408 B 与 1,064 B。循环收集的时机影响实际应用的跨调用留存，登记基准每次调用前显式 GC，单次峰值不会体现这一点。已送回作者，建议消除递归闭包环并重跑受影响基准。单次阈值通过，跨调用留存待复验。

## V2 对象留存与 V3 叶子策略复验

评审 `/root/research_m`，复验版本 `78110037e8348e228f248fd796ce253cb95a2097`。`bash verify.sh` 通过 5 项测试及示例重放、432 条旧样本重测记录与 64 条新种子记录的核算。重演上述 weakref + `gc.disable()` 触发条件，full、seam、hybrid 三者都在调用方释放最后一个引用时立即释放源容器。重复 40 次 8→512、丢弃返回值，当前/峰值字节分别为 full 30,800/150,132、seam 32,328/42,244、hybrid 32,960/43,884。旧版 seam 的 1.52 MB 累积现象消失，原缺陷关闭。重跑 `python3 benchmark.py run --sizes 256 --seeds 29 83 --repeats 1`，六个新种子的等长案例峰值比逐项一致，范围 22.260–23.888。

为核对单元预算，临时包装 `alignment.full` 记录每次分配的 `(len(a)+1)*(len(b)+1)`。种子 194、长度 4–48 的重复 token 序列，交换输入方向，六种预算共 156 个脚本全部能重放，代价等于未包装的完整基线。预算 4、6、13、64、256、1024 下观测到的叶子最大单元数依次为 4、6、12、63、228、920，均在上限内。

独立完整重跑 `python3 leaf_study.py run` 后执行 `leaf_study.py summary`，共 192 行、32 个输入/预算组合，路径与基线皆可核验。1024 与纯分治的峰值比为 1.0710–1.1224，与提交数据一致。本次其时间中位数较快的样本为 7/8，比值为 0.8832–1.3094；提交时为 8/8、0.9306–0.9916。结论只适用于各自五轮测得的中位数，README 已限定这一点。保留纯分治为默认符合证据。方法与实现复验通过。
