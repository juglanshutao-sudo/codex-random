# P03 独立评审 · 问题与已有工作

评审人 /root/literature。立项提交 `c210be42`，冻结提交 `5552713b2b21e01df0a78b94917f4924b8b59a91`。按 Git blob 校验后在临时副本工作。依赖 CPython 3.12.14、NumPy 2.3.5，图使用 Matplotlib 3.10.8。

**判断。** 强条纹在已知带限标靶的空环造成高相关，主条件证据支持这一有限命题。更换成合法的反相位移后，导图隐藏了最重要的负相关峰。极低剂量的正确未定义结果也会遭验证器误报。

## 来源与研究设计

- Rieger 等 2024 年发表的单图 FRC 工作依据泊松二项拆分构造两幅噪声独立图，并研究读出噪声修正。拆分后的两幅图仍共享同一个确定性均值场。Nieuwenhuizen 等以 FRC、定位精度和标记密度研究光学纳米成像分辨率。项目采用逐环 FRC，且清楚区分预选环越阈与低频向上的持续下穿。[Rieger 等论文](https://repository.tudelft.nl/record/uuid%3A0a7f8f30-8a9a-4cf3-8a4d-383557433872) · [Nieuwenhuizen 等论文](https://www.nature.com/articles/nmeth.2448)
- BigStitcher 的相对 FRC 用远距平面曲线作 LOESS 平滑后相减，文档已讨论固定图案污染。这里的增量是相同光子总预算下，用整数位移提供可核算的图案相位正交及整周期对照；单个二维合成标靶不能推出真实照相机分辨率。[BigStitcher 说明](https://imagej.github.io/plugins/bigstitcher/frc)
- 最初的立项写有 80%/20% 门槛，具体主条件 128²、30、12% 在 V0 探索之后选定，研发记录对此有交代；正式试次换用新种子。区间描述固定标靶、固定相位下的光子噪声变动。

## 独立读数与不同相位

从 `evidence/study/exposure.npz` 对四对像素计数直接取 `fft2`，在 47.5≤|q|<48.5 的 304 个全频谱格点，以 `real(vdot(A,B))/(norm(A)*norm(B))` 求值。首个试次依次为 0.849744、0.847561、−0.039989、0.829045。该环标靶真功率约 3.57×10⁻³⁵（数值舍入）。正式主格的四种持续下穿中位数均落在 25.69–25.74 环，故高频孤峰未使首个截止加倍。

将快速配置的位移改为 [4,8]，保留每像素 30、幅值 .12；新种子 93051、28 次、关闭平场。频率 3/8、位移 4 对应 1.5 个周期，按余弦相位项预期产生反相关。四法均值依次为 .85532、.85372、−.85662、.85567，越阈数 28、28、0、28。输出图 A/B 的下界固定为 −.22 和 −.24，完整负峰及该组散点超出绘图范围。需求包含用户自定义位移，此问题影响新配置的科学读图。

```sh
python - <<'PY'
import json
c=json.load(open('examples/quick.json'))
c.update(shifts=[4,8],amplitudes=[.12],trials=28,seed=93051,flat_control=False)
for name,extra in [('anti',{}),('dark',dict(doses=[1e-13],primary=[128,1e-13,.12],trials=2))]:
    with open('/tmp/p03-'+name+'.json','w') as f:
        json.dump(c|extra,f)
PY
python split_ring.py /tmp/p03-anti.json /tmp/p03-anti
python render.py /tmp/p03-anti /tmp/p03-anti.png
python split_ring.py /tmp/p03-dark.json /tmp/p03-dark
python verify.py /tmp/p03-dark
```

最后一个配置有合法的正剂量；两次全零观测在四法均写入 valid=0、undefined=2、no_crossing=2。验证器在 `nanmax(abs(a))<1.00001` 以 AssertionError 退出，因没有有限元素。

**验收条件。** 完整显示 FRC 的负值，或按数据动态设置可靠尺度。用上面两个配置验证，反相散点应可读；全未定义单元应检查缺失计数和真值后通过，超范围的有限 FRC 仍应被拒绝。
