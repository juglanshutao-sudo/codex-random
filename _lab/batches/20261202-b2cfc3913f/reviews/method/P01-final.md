# P01 方法复验结论

独立评审 /root/method 于 2026-12-03 复验 Git 冻结版本 `3a6dd83d337805d1ad8734632852b12f24bc6387`，使用 CPython 3.12.14。V1 提出的观测失效归类、配对分母两项均已关闭。数值地板与无噪声临界偏移也通过复验。接受固定配置下的模拟结论。

## 复现命令

在批次 reviews/method 目录运行冻结树独立复算。其余三条在该版本的项目目录运行。

```sh
python -B check_method.py P01 3a6dd83d
```

```sh
python -B verify_edges.py
python -B diagnose.py --study evidence/study --out /tmp/bragg-method-v3
diff -qr evidence/diagnosis /tmp/bragg-method-v3
```

冻结树中的 15 项测试通过。项目 study 命令重建的六个文件逐字节一致。评审用 draws.csv 的原始扰动和所有峰对之差独立求解，81,000 个拟合的数值或失效原因全部吻合。高噪声反例有四个非正原始样品，三种方法现均得到 nonpositive_observation。无噪声反例的两项误差最高为 2.84×10⁻¹³，输出 at_numerical_floor。

补充分析的两个 CSV 均可按字节重建。评审另从 trials.csv.gz 逐 trial 合并两种跨度，在全部九个真值/偏移组合中复算四种成败状态数及逐对误差差值的中位数。400 µε、偏移 +1.50 mrad 时共同有效、仅窄、仅广、两方无效分别为 208、19、51、222。共同有效组内广角减窄角的尺寸误差和微应变误差中位数为 +782.51 nm 与 +108.69 µε。标样无偏移时，483 个共同成功试次的两项中位误差从 13.613 nm 和 126.463 µε 降至 3.573 nm 和 28.554 µε。

另外用标准库 statistics.linear_regression 在六档跨度下拟合 cosθ 对 sinθ，独立求临界偏移。12 个无噪声上下探针的临界值偏差小于 10⁻¹² mrad，0.999 倍处均为有效，1.001 倍处均为非正截距。20° 与 100° 的无噪声临界偏移分别为 1.422713 和 1.496884 mrad。

共同有效比较的结论适用于成功子集，+1.50 mrad 时仍有 292 个试次至少一侧失败。真实仪器、峰强相关噪声及混合线形不在实验范围。具体 20% 与两百分点门槛独立可追溯的 Git 提交与原数据同次，这一历史限制已在作品中披露。

## 数值条件补丁的再次冻结

同一评审人于 2026-12-03 追加复验 `fcc6836229954c3f30a2b0da49036cf6a241fb04`。下节继续追踪代表性低于双精度分辨率的正扰动。重新执行 `python -B check_method.py P01 fcc6836229954c3f30a2b0da49036cf6a241fb04`，16 项测试通过，六个主实验文件逐字节匹配，81,000 行独立求解以及成对敏感性结果再次相符。

另外通过实际 CLI 的 stdin 配置入口运行下面的四次无噪声实验。跨度 20° 的窄角误差为 1.42×10⁻¹⁴ nm 和 2.84×10⁻¹³ µε，得到 at_numerical_floor。跨度 10⁻⁶° 时误差为 2.33×10⁻⁶ nm 和 2.20×10⁻⁵ µε，10⁻¹²° 时达 1.00156 nm 和 9.57747 µε，两次得到 numerical_conditioning_only。10⁻²⁰° 时六个角在浮点表示中退化，summary.csv 记录 1 个 degenerate_angles，无有效估计，判决为 no_valid_pair。

```sh
python -B - <<'PY'
import json, subprocess, tempfile
from pathlib import Path
for width in [20, 1e-6, 1e-12, 1e-20]:
    cfg = json.loads(Path("settings.json").read_text())
    cfg.update(sample_noise_mrad=0, standard_noise_mrad=0, bias_mrad=[0],
               strain_ue=[400], trials=1, spans_deg=[width,100], narrow_deg=width, wide_deg=100)
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["python", "-B", "experiment.py", "--config", "/dev/stdin", "study", "--out", t],
                       text=True, input=json.dumps(cfg), check=True)
        print(Path(t, "decisions.csv").read_text())
PY
```

另用相同入口检查精确模型的启用边界。跨度 10⁻⁶° 留下 +0.10 mrad 的标样偏移后返回 not_supported；20° 窄角分别仅保留样品或标样噪声时，试次 0 均按普通门槛判作 supported。这三项单试次结果仅用来检验标签分支。最终结论为通过，极窄角误差仍保留在原始文件中，用户可据此检查浮点可辨识性。

## 极弱正扰动的最终冻结复验

最终受审版本为 `18f74588a60990e27c24a1c1e11827b79b46a57c`。2026-12-03 运行 `python -B check_method.py P01 18f74588a60990e27c24a1c1e11827b79b46a57c`，17 项作者测试通过，六个主实验文件逐字节一致，81,000 个拟合的独立复算及 V1 的高噪声反例均通过。

评审对四种窄角和七种扰动配置运行了 28 次实际 study CLI。宽角均为 100°，应变 400 µε，三个 trial，每个条件一共对照 36 个进入校正回归的宽度。分别在样品噪声、标样噪声、标样共同偏移中单独放入 10⁻²⁰ mrad 后，四种角窗均有 0/36 个校正宽度改变；每一试次的校正法失效原因、斜率、截距、尺寸及应变也与全零扰动相同。10⁻⁶° 和 10⁻¹²° 继续给出 numerical_conditioning_only，10⁻²⁰° 仍为 no_valid_pair，20° 仍为 at_numerical_floor。先前相同输入却能改变判定的反例已关闭。

将样品噪声提高到 10⁻¹⁵ mrad，两个极窄但未退化的角窗实际有 20/36 个宽度改变，局部分辨率保护仍抑制数值量级内的相对改善。提高到 10⁻¹² mrad 时，10⁻⁶° 的 36 个输入均改变，得到 supported；10⁻¹²° 则有一方无有效解，返回 no_valid_pair。20° 常规角窗、0.10/0.06 mrad 正常噪声得到 supported。此处三次试验仅用于检查判决边界。默认 500 次比较仍以原始试验与独立复算为依据。

以下命令除复算输入和判决，也给出了正噪声进入回归前后是否真正可区分的直接观察。依赖项目生成器复原观测，未调用待审的分辨率函数。

```sh
python -B - <<'PY'
import csv, json, subprocess, tempfile
from pathlib import Path
from bragg import angles_for_span, disturbances, peaks
base = json.loads(Path("settings.json").read_text())
for span in (1e-6, 1e-12, 1e-20, 20):
    for s, r, b in ((0,0,0), (1e-20,0,0), (0,1e-20,0), (0,0,1e-20),
                    (1e-15,0,0), (1e-12,0,0), (.1,.06,0)):
        cfg = dict(base, spans_deg=[span,100], narrow_deg=span, wide_deg=100,
                   sample_noise_mrad=s, standard_noise_mrad=r, strain_ue=[400],
                   bias_mrad=[b], trials=3)
        changed = 0
        for w in (span,100):
            angles = angles_for_span(w)
            ref = peaks(cfg, angles, 400, 0, [(0,0)]*6)
            for i in range(3):
                obs = peaks(cfg, angles, 400, b, disturbances(cfg["seed"],i))
                changed += sum(p["corrected_rad"] != q["corrected_rad"] for p,q in zip(obs,ref))
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["python","-B","experiment.py","--config","/dev/stdin","study","--out",t],
                           input=json.dumps(cfg), text=True, check=True, capture_output=True)
            decision = next(csv.DictReader(Path(t,"decisions.csv").open()))["decision"]
            print(span,s,r,b,changed,decision)
PY
```

最终结论为通过。对已发生变化的输入，32 ULP 余量依赖双精度上的一阶局部敏感度；本次支持其作为数值诊断的限定用途，未建立所有参数范围的严格误差上界或实际仪器的测量分辨率。
