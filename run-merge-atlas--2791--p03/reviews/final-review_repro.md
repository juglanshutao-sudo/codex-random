# P03 · V3 最终复验

独立评审人 `/root/review_repro`，未参与设计或实现。提交 `e433cbf2ab15f1b7311b994088f1340725cdbce3`，项目树 `0e856305cf360079d4207fd6adcd8d73b51f73b9`，Linux x86_64，CPython 3.12.14。仅在冻结归档的独立副本执行。

**通过。** V1 三份评审共同发现的错误回执已经在默认入口被拒；数学证明、回执内部一致性和重做磁盘合并三种保证分别可见。

```sh
python -B -m unittest -v
python -B reproduce.py --check
python -B replay_study.py --check
python -B atlas.py plan --fanin 2 --disk 1 1 2 5 > receipt.json
python -B atlas.py verify receipt.json --replay-disk
```

全部退出 0，14 项测试通过；43 种布局、172 行策略比较、96 项预算与 6 份原始证据逐字节匹配。Canterbury 最终 SHA-256 仍为 `a1a02a45d9abfda2befa8875a346955a5b61f3fc2d14f8806317bdb8fe340069`。初审自己的正向归并枚举在 100 个多重集、343 个预算上再次全部匹配。

以上述 receipt.json 为起点，每次重读原 JSON 修改一处。把 disk.shortest.written=999999，默认 verify 退出 2；把 disk.expected_sha256 改为 bogus，默认 verify 也退出 2。另把三份摘要全部改为同一串 64 个 a，默认验证报告 disk_receipt=consistent、physical_replay=false；加 --replay-disk 后退出 2，提示不同于新回放。原回执的物化额度 41 B 退出 2、42 B 返回 physical_replay=true。四项结果明确划定核验范围。

V3 重新物化 9 棵 Pareto 见证，Canterbury 前八段四路归并在深度预算 2、3 下实际写入 2,998,597 B、2,586,714 B，两者相差 411,883 B。可用 `python -B atlas.py replay-witness evidence/canterbury-first8-certificate.json --budget 2`（再改为 3）复跑。V3 深化了真实回执与见证，原有八段精确上限和应用层有效载荷计量持续保留。V1 评审提到有限并行度或有序重排的时间模型仍是其他研究方向，当前结论没有声称能推断磁盘设备工期。
