# 独立初验 · 问题与文献 · P03

评审者 /root/literature 未参与开发。V1 为 0c9101cd3f3c4fce96ac5cd295466c696b4fa7f1，冻结树 15f3909260f695776be5a08dfb9579ba902eac77。以 git rev-parse 验树，归档到 /tmp，Python 3.13.5、NumPy 2.2.4、SciPy 1.15.3。核读 evidence/protocol.md、wilks.py、verify.py、rates.csv 及 README。

## 文献与估计对象

JMP Nonparametric Intervals 给单侧上限的次序与二项概率。R tolerance 手册 np.order 以次序条件反解需要多少独立观察。Assaad 与 Choudhary 原文 §1 的 A.1/A.2 分别要求连续相同边际和独立受试者、受试者内可交换；式 (2) 列出每件权重 1/(n k_i) 和 1/N，§5 处理重复测量的容许区间。选取每批预定同位的一次测量可避免把重复读数当独立，保障的总体是新批的那个位置；不能据此把新批任取一件、产量加权总体或事后挑位也纳入保证。[JMP 19.2](https://www.jmp.com/support/help/en/19.2/jmp/statistical-details-for-tolerance-intervals.shtml) · [np.order](https://search.r-project.org/CRAN/refmans/tolerance/html/nporder.html) · [Assaad 与 Choudhary](https://ecs.utdallas.edu/~pkc022000/assaad_choudhary_JNPS_2013.pdf)

实跑 `python3 wilks.py audit demo/duplicates.csv --position 1 --target latent --rounding floor --step .1`：60 行但 20 个独立批，最小批数 59，缺 39，最大可得置信度 .6415140775914581，rank 与 upper_limit 均 null。这与 1−.95^20 一致。研究实例是生成数据，文献的现实例子未用作此次输入。

## 可解的 24 个中间相关格尚未进入正式验证

verify.py 的 analytic 对 pooled、m>1、0<ρ<1 直接 return None，但 V0 协议承诺对可以精确计算的格以 5 个蒙特卡洛标准误对照。取阈下概率 t=F(a)，依每种方法选真实分位或相应量化边缘。单批 m 行中的阈下计数 K 具有生成函数 G(z)=ρ[(1−t)+t z^m]+(1−ρ)[(1−t)+t z]^m。不同批独立，所以总计数的分布是 G(z)^B。成功率取次数 0…r−1 的系数和。这个机制是论文之外的自设共享硬币模型，递推只验证该模型，其数值不推出一般相同 Pearson 相关的联合分布结论。

审者独立实现上述多项式卷积，用冻结 rates.csv 的 B、m、ρ、秩及格宽重算全部 24 个跳过格。最大 |观测−精确|/MCSE 为 1.5648924，未推翻已报模拟率。例如 20×3、ρ=.5、均匀、pooled_raw 取最大值，达成率精确为 1−(.5×.95+.5×.95³)^20=.8680633352，发布模拟为 .8658（四舍五入）。该解析中间点比仅核两个端点更能独立检出共享硬币的实现错误。

验收期望将批计数卷积或等价有限和纳入独立核验、给出 24 格明细与误差，再核到 189 格。说明“所设混合模型的精确结果”和“任意相关结构下的批代表保障”的区别。初验未发现三种报告目标的中心数学结论遭反驳。
