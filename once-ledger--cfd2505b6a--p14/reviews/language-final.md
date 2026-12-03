# P14 V3 独立终验 · 只交一次

20261202-cfd2505b6a / P14，review_language。冻结提交 `e4b677774bad57ee5bb60d1bf89f4b34f7565409`，按目录对象单独展开运行。Linux 6.18.64 x86_64，CPython 3.12.14。V1 手写证明和篡改脚本重跑以 PASS 结束；本轮另写下列带嵌套拆分和两条生产规则的题目。

```text
linear stock : Triple;
rule unroll : Triple -o (Thread * (Thread * Thread));
rule wind : (Thread * Thread) -o Twin;
goal Twin * Thread;
proof (split (app unroll stock) a tail (split tail b c (pair (app wind (pair b a)) c)));
```

将它保存为 weave.once；另复制前三行，添上 `goal Twin * Twin;`，保存为 weave-short.once。下列命令可在项目目录重放。

```sh
python3 ledger.py check weave.once -o /tmp/weave.json
python3 verify.py weave.once /tmp/weave.json
python3 ledger.py solve weave.once --work 1 -o /tmp/weave.json
python3 ledger.py solve weave-short.once --depth 0 --work 1 -o /tmp/weave-short.json
python3 verify.py weave-short.once /tmp/weave-short.json
python3 reviews/language-proof-replay.py .
python3 -m unittest discover -s tests -v
python3 experiment_weights.py > /tmp/weights-observed.json
diff -u evidence/weights-observations.json /tmp/weights-observed.json
```

1. 三股线拆出 a、b、c，将 b、a 合为双股，交付 c。树根为 `*-E [stock] ⊢ (Twin * Thread)`。只复制 verify.py、files.py、kernel.py、syntax.py 到单独目录也能重放，指纹为 `dd6a79bf5823d6df5fa0aa7890ed99b17467a21cd0a6f76fe875298d84e408b3`。
2. 向同一输出路径把上述题目的搜证预算降至 1。退出 3，stderr 报“本次未生成证书，若目标已有文件则保留原件”并给出该路径；旧证书逐字节保留。把手写项改为 `proof stock;`，退出 2，也给出该回执并保全旧文件。V1 的终端旧文件问题已关闭。
3. 想得到两份双股线，便需 4 根基础单线。对方程组取 Thread=1、Twin=2、Triple=3，unroll 和 wind 的净权重都为 0，而库存 3、目标 4。实际求解在零子目标和零分割时退出 1，证书的上述六个量均与手算一致。四文件核验返回 `VERIFIED weighted-obstruction 2caddfa0eb597962e97be4366326bc4f732d109186f39b4b5ced1053c1c1f967`。分别将 Twin 系数改为 1、stock 小计改为 4、目标小计改为 false、wind 净权重改为 1，这四份 JSON 均被独立进程拒绝，退出 2。
4. 原 19 项测试通过，729 组小矩阵与差额的实验输出和发布记录逐字相同。旧格式证明及单原子反证、工作界、资源重复消费和重复证书键也经 V1 附件重验。

终验通过。上述证据覆盖教学语言的正常入口、文件保存、证明重建及有理数域中可分离的守恒障碍。方向性或整数奇偶造成的不可达性仍可能得到 UNKNOWN，未将有限材料推广为判定过程。
