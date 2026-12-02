# P01 · V3 独立科研审查 A

**Verdict: pass。** 新的 shared gain/offset 联合模型、物理协方差、一阶增益抵消与六个区间质量结论经本轮重新核验成立。没有发现需阻塞交付的理论或统计错误。本结论限于明确给定的知识分布；不构成对真实仪器误差或七项联合覆盖概率的保证。

## 身份与版本

- 实际 reviewer：`/root/research_a`；role：`A`；`implementation_participation=false`。
- 审查日期：2026-12-02。本轮在工作区恢复后重新读取、运行；先前丢失的 A 日志未被复造或作为当前证据。
- reviewed_commit：`a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c`。
- reviewed_tree：`145fdfc94cb8c54cb2203149739e99c285511eb6`。
- reviewed_source_sha256：`d4a56cabbd0a7844cb208276f6e54ecff9eb995b0eee5cdce219b1d3fcbd9b1c`。
- 使用批次 `source_manifest.py` 得到 57 个非 bookkeeping 文件的清单，再逐文件核对当前磁盘 SHA256；差异为 0。完整清单保存在 `research-a-v3/source-manifest.json`。没有修改生产文件。

## 实际读取和初看图

先实际打开 `evidence/study/map.png`，再阅读本轮 README/协议解释；原始观察保存在 `research-a-v3/initial-visual-observations.md`。图的主要信息可读，但它属于旧加性模型，不能替代新增 gain/offset 实验。随后阅读 P01 brief、REVIEW、README、`docs/calibration-protocol.md`、`docs/references.md`、`model.py`、`calibration.py`、`propagate.py`、`moments.py`、CLI、V1 protocol/cells/map/summary 和 V3 七组 input/case JSON。V3 协议坦白标为恢复性重现，作者已知道先前输出，不能称为盲预注册。

### 一手方法核对

本轮实际打开 NIST TN 1297 Appendix A 的 A.1–A.5，核对 A-3 的协方差交叉项和均匀分布标准不确定度；打开 BIPM JCGM 101:2008 PDF，实际读取 §5.6–5.10，特别区分标准差线性传播与高斯区间概率的附加条件。来源支持方法，不直接证明本项目任何一个数值结果。

- NIST：<https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-appendix-law-propagation-uncertainty>
- BIPM：<https://www.bipm.org/documents/20126/2071204/JCGM_101_2008_E.pdf/325dcaad-c15a-407c-1105-8b7f322d651c>

## 理论与独立核验

### P01-A3-C01：联合物理模型与完整预算

写 \(s=1+G\)，两通道读数是 \(s v_i+B+E_i\)、\(s v_o+B+E_o\)，其中 \(G=gX\)、\(B=b(\rho X+\sqrt{1-\rho^2}Y)\)，独立 \(X,Y\sim U[-1,1]\)。因此 \(\operatorname{Var}G=g^2/3\)、\(\operatorname{Var}B=b^2/3\)、\(\operatorname{Cov}(G,B)=gb\rho/3\)。独立推导：

\[
\operatorname{Cov}(V_i,V_o)=\{v_i v_o g^2+b^2+(v_i+v_o)gb\rho\}/3.
\]

逐项独立构造物理协方差，六例与已保存结果最大绝对差为 \(1.74\times10^{-18}\)。公共 gain 的一阶系数为零，offset 系数为 \(r/d\)，\(d=v_i-v_o\)。因此总一阶方差只含参考电阻、offset 和两个独立读数项；固定 b 时不随 rho 改变。独立公式与六例预算数值完全一致；两个 margin 的方差分别为 151693.6666666668 与 41627173.66666652 Ω²。这并不意味着有限增益下的输出分布与 rho 无关。

### P01-A3-C02：纯增益不是有噪声的比值

无其它误差时 \(rsv_o/(sv_i-sv_o)=rv_o/d\)。用 65 位 Decimal 在 201 个 gain 值上直接计算物理比值，最大偏差为 0 Ω；生产 full variance 为 0，diagonal ablation 为 194940000.00000018 Ω²。后者展示遗漏负交叉项造成的假方差。单点分布的该区间质量是 1，不能强行称为恰好 95%；C2 明确排除了该例，处理恰当。literal reference 的舍入误差被单独保留后才恢复解析原子，未把其隐藏成随机噪声。

### P01-A3-C03：不依赖作者随机参考流的区间质量

新写 `research-a-v3/independent.py`，给定 X、Y、Eo、A 后，将事件 L≤R≤U 反解成 Ei 的区间，解析积分独立均匀 Ei，再对其余四维做 Gauss–Legendre 求积。该路径不调用生产 sampler 或 reference。20 与 32 节点/维的结果最大变化为 1.81×10⁻⁵；32 阶结果如下。

| margin / rho | 独立区间质量 |
|---|---:|
| .10 / −.8 | .9504008008 |
| .10 / 0 | .9501254504 |
| .10 / +.8 | .9502503902 |
| .025 / −.8 | .9502381094 |
| .025 / 0 | .9502868535 |
| .025 / +.8 | .9500930902 |

六个值都位于作者独立 Philox binomial band 内，也都满足 C2 的 [.94,.96]。另实际重跑七组 `evaluate`，新生成完整结果与七个保存的 case JSON 逐对象相同。检查了原始 counts、calls、band 与 summary 的对应关系。这里的求积加密是数值稳定性检查，不能充当严格积分误差界。

C3 的上端点差为 −11.8553577 Ω（margin .10）和 −61.9553319 Ω（margin .025），只是指定共同随机流下的描述结果；未见它被冒充为有置信保证的普遍单调定律。

### P01-A3-C04：极点矩与旧结论保留

正分子有上下界时，k 阶矩是否有限等价于积分 \(\int_0^\epsilon d^{\alpha-k-1}\,\mathrm{d}d\) 是否有限。接触边界的 \(\alpha\) 是活动独立误差端点阶数之和，故要求 \(\alpha>k\)。新运行单 uniform 接触、双 uniform 接触、uniform+triangular 接触与 crossing 四例；mean/variance flags 分别为 (false,false)、(true,false)、(true,true)、(false,false)，全部符合独立推导。V3 affine 模式有严格正支撑限制，未宣称它支持 crossing。

新增 `legacy-audit.py` 从保存的 CSV 重算 H1 witnesses 为 [0,3,8,11,16]。对 H2 两个格点，独立四维积分给 SD=12.9253037993、7.7676873590 Ω；GUM 相对误差分别 −0.0190%、−0.00301%，均通过 2% 阈值。另对仅输入读数误差 U[−.1,.1] 的解析 reciprocal-uniform 例，生产求积与精确均值/SD 相差 9.1×10⁻¹³ / 4.1×10⁻¹² Ω。六个 capped 格点继续保留，不等同于端点精度已达标。

## 可复查操作、结果和边界

在项目目录运行 `python docs/reviews/research-a-v3/independent.py` 与 `python docs/reviews/research-a-v3/legacy-audit.py`，均 exit 0。新脚本、完整 JSON 和 stdout 随报告保存。命令第一次写入时误带一层项目路径而报文件不存在，未改生产文件；随后改为项目内相对路径成功执行。尝试读取不存在的 `bridge_ratio/study.py` 后确认研究入口位于 `__main__.py`，已实际读取；不将失败尝试算为验证。

未逐个重跑原 24 格点大样本 study；已从 raw values 重算其判断并独立检查 H1/H2 的关键机制。未建立 V3 rho 端点差的联合置信带，也未验证任意非均匀独立噪声组合的整个参数空间。V3 的方法质量 band 按每个 case 的三方法调整，七个 case 合取不是 95% 家族保证。未重新运行所有 CLI 输出 CSV 的逐字节 round trip；本轮核验是七个 case JSON 的完整重算相同。没有实物仪表验证。

## 结论与问题记录

`findings=[]`：本轮没有足以要求修改的实质问题。以上 C01–C04 是稳定核验编号，不伪装为缺陷。适用范围、恢复后协议的非盲性、原子分布与极点限制均与结果相符。后续若改生产模型、随机协议或保存结果，应按新 source hash 重新审查；当前无需作者修复。
