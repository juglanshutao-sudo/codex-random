# P07 修正和 V3 独立验收

对象为 e3dc515 的 git archive，评审者为 P10 负责人。原发现见 [首轮评审](P07-review.md)。

- 重跑同一方向性样例与参数。Markdown 现在清楚写出 1 > 0.99999990000000005，两个单位反射的回损都为 0，CSV 与报告一致。原问题关闭。
- 使用新目录重建带相干激励证书的实测档，passivity.csv 与提交中的 101 行证书逐字节相同。独立以 NumPy loadtxt 从原 GHZ/RI 文件按列序 S11/S21/S12/S22 构造 101 个矩阵，对每个矩阵做 SVD，并把 CSV 的两个复激励乘回原矩阵。SVD 对程序 σ 的最大绝对误差为 3.33×10⁻¹⁶，回代所得范数对 SVD 的最大误差为 3.33×10⁻¹⁶，输入单位范数误差最大 2.22×10⁻¹⁶。阈值 1.001 时 0 个越限，101 个布尔值均相同。
- 运行 9 个现有单元测试全部通过。实际测量为单个器件的子集，未做物理仪器复测。

从冻结目录运行：

```sh
python3 portpaper.py fixtures/known-ri.s2p "$tmp/precision" --min-rl-db 1e-10 --max-delta 0.9999999
python3 portpaper.py fixtures/thru-100-excerpt.s2p "$tmp/coherent" --passivity-tol 0.001
python3 -m unittest discover -s tests -v
```

数值复验所用核心表达式：

```python
s = (data[:,1::2] + 1j*data[:,2::2]).reshape(-1,2,2).transpose(0,2,1)
ref = np.linalg.svd(s,compute_uv=False)[:,0]
witness = np.linalg.norm(np.einsum('nij,nj->ni',s,a),axis=1)
np.testing.assert_allclose(ref,given,atol=1e-14,rtol=0)
np.testing.assert_allclose(ref,witness,atol=1e-14,rtol=0)
```
