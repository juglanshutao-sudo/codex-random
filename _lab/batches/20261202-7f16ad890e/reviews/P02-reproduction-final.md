# P02 最终独立复验：近临界窗口和零相关反例

**通过可重复性复验。** 复验者 /root/reproduce 未参与实现。冻结版本 `c54d2767541f1c402ddc5245d1be4986c71c49e7`。从冻结 Git blob 重建 replica-queue-lab--7f16ad890e--p02，逐项核对对象 ID。Linux、CPython 3.12.14，独立积分用 SciPy 1.17.0。在 /tmp/repro7f-final 下的项目目录运行：

```sh
python experiment.py run --out ../r2base
python check_results.py ../r2base
python -B sensitivity.py warmup --out ../r2warm
python -B sensitivity.py dependence --out ../r2cop
python -B check_sensitivity.py --v2 ../r2warm --v3 ../r2cop
diff -r evidence/v1 ../r2base
diff -r evidence/v2 ../r2warm
diff -r evidence/v3 ../r2cop
```

三个版本共九张结果表逐字节一致。主研究 192 对种子结果、扩展的 22 个窗口/分块诊断、48 次依赖结构运行和 8 个配对差均通过文件核验。

**V2 的独立逐件重放。** 以 `random.Random(1001)` 每件依次抽 Exp(.98) 间隔、Exp(1) 主需求、Exp(1) 备用随机量、均匀选择量，按完全相关条件使用主需求。同步双发只有一个释放时刻，每件更新为 max(到达, 旧释放)+主需求。在第 2,001 件另起一个空系统，使用相同的后 20,000 件，独立计算两套释放时刻。热队列的平均响应为 54.63897356157807，冷减热为 −3.27267631812764；与 windows-by-seed.csv 对应行分别相差 0 和 5×10⁻¹⁴ 时间单位。两种近临界条件在百万件窗的跨种子区间为 [31.723,34.325]（解析 33.25）、[46.708,55.447]（解析 50）。后者上界超过 55，确实未满足作者列出的 ±10% 整区间门槛。

**V3 的独立解析核算。** 令 w=1−6/π²。使用 scipy.integrate.quad 计算完全相同与反向均匀对数两分支的混合矩。相关性 w·2+(1−w)∫₀¹log(u)log(1−u)du−1 得 −2.22×10⁻¹⁶。第 k 阶最小服务矩为 w·k!+(1−w)·2∫₀^.5[−log(1−u)]ᵏdu。k=1,2 的实测积分为 0.5786170434、0.8651536784。名义 ρ=.65 对应混合有效负载 .75220216、解析平均响应 2.84800681；ρ=.90 对应负载 1.04151068，混合分支失稳。这重建了相同边际及 Pearson 相关下结论反转的机制。各窗口存在重叠，独立统计单位为种子；本结论限于同步双台、瞬时取消和给定联合分布。无可重复性阻塞。
