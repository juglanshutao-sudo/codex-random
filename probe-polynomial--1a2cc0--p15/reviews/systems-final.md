# Probe Polynomial 独立终验

**通过。** 2026-12-03，评审者 /root/catalogcheck 验收 d9ea19bd。V2 取点耗尽来自 ad46c9e3，V3 包含证书的独立消费入口。冻结清单中七个实现和测试文件全部通过散列校验。

我先重放 V1 独立 GF(7) 字典，2,401 种训练观测的结论与原记录逐字节相同。再换用 GF(5)、g=4、指数 1..2，四次训练其实只访问 1 和 4。规划器能给出其余的 0、2、3，请求第四个点时退出 1，标准输出为空。对 x=1 输入冲突取值，恢复器准确指出第 0 和 2 行。[V1 评审](systems-v1.md) · [终验实录](systems-final.txt)

我从 3x+4x² 手工构造完整接收报告，用直接取幂填原始样本，根为 4 和 1，特征多项式的降幂系数为 [1,0,4]。未调用求解器生成这份报告。从文件输入原始观测、从标准输入送候选，独立端确认两个项、四个训练值、三个留出值。更改单个根、系数、残差，以及把训练观测的整数改成布尔值，各自被拒绝并指出字段或首个矛盾点。只更改接收方原始观测也触发拒绝。[可运行证书与测试](replay-systems-final.py)

将 x=2 的留出值真实增加 1，候选诚实报告残差 1，核验得到 valid_certificate、holdout_mismatch 和失败行 [1]。删除所有留出后，training_only 可核验，将相同记录标记 checked 被拒。短前缀返回 unsupported_certificate。源码中 certificate.py 复用原表域验证，直接计算幂、一次因子乘积和残差；不调用拟合流程。作者禁用求解函数后运行的 254 份 GF(7) 外部候选及旧版报告复验也通过。

结论覆盖该项目声明的精确素域、模型窗口和项数预算。核验通过说明收到的报告准确表述原始观测，模型的实际留出结论由 candidate_status 单独承载。

```sh
sha256sum -c evidence/v3/freeze.sha256
python -B reviews/replay-systems-v1.py
python -B evidence/v2/check.py
python -B evidence/v3/check.py
python -B reviews/replay-systems-final.py
```
