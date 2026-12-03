# 独立研究终验 A · 缺货后的第二选择

评审人 `/root/research_context`。研究冻结版本 `4c0c6467b4ec9f224993cef62df28582e9a6044a`（`4c0c6467`），2026-12-03。在独立目录取该提交的文件运行。

**该版本的研究结论通过。** README 表格、图示说明及阶段记录均已说明，confounded 只让训练中的客群随可售状态变化，随后所有订货策略面向共同、稳定的留出客流。复跑 [V1 独立探针](context-v1.md)，此组配对均值 −7.943779；两个预注册方向的 40 次重复各为 +0.336883 与 +0.161696。单品稀有时只比较有估计的 32 次，全双品状态为 0 次。零代价结论仍限定于所设成本及客流模型。

我直接用零价逐次留出的成交数和首选成交数求重订货前的交点，并从逐次重新计价表核对 0.25 的结果：

```sh
python -B - <<'PY'
import csv,statistics as s
def read(path): return list(csv.DictReader(open(path)))
rows=read('evidence/replicates.csv')
for name in ('A_to_B','B_to_A'):
    def by(m):return {r['rep']:r for r in rows if (r['regime'],r['method'])==(name,m)}
    a,b=by('exposure'),by('naive')
    dc=sum(float(b[k]['cost'])-float(a[k]['cost']) for k in a)
    nx=sum((int(a[k]['sold'])-int(a[k]['first']))-(int(b[k]['sold'])-int(b[k]['first'])) for k in a)
    print(name,'break-even',round(dc/(nx/300),7))
for policy in ('frozen','reoptimized'):
    v=[r for r in read('evidence/v3/repriced-replicates.csv') if (r['regime'],float(r['fee']),r['policy'],r['method'])==('A_to_B',.25,policy,'exposure')]
    print(policy,len(v),round(s.mean(float(r['saving']) for r in v),6),round(100*s.mean(float(r['first_fill']) for r in v),4))
PY
```

固定订单的两个平均损益平衡费分别为 0.1068510、0.1666538。在 A 常转 B、费率 0.25 的 40 次配对试验中，冻结、重新优化各节省 −0.451325、+0.044137，首选满足率各为 33.6851%、57.9141%。单价表示商家对实际替代件的额外服务损失，固定概率生成器没有价格诱导的需求反应。文档亦已把冻结的两策略交点与已知总体参数下最优订单的切换点分开。

三篇参照已分别研究售罄时点的信息结构、多品组合与库存决策、以交易数据经 EM 恢复首选需求。当前成果依赖时段暴露、单次成交和稳定首选，没有用本文两种方向的合成成本估计现实门店收益。[Anupindi 等](https://doi.org/10.1287/mksc.17.4.406) · [Kök、Fisher](https://doi.org/10.1287/opre.1070.0409) · [Vulcano 等](https://business.columbia.edu/sites/default/files-efs/pubfiles/5397/vanRyzin_Estimating.pdf)

## V4 导出终验

**最终通过。** 修订版本 `ca5f84664b228a3a2f355355abe0e7e0be8d2bf2`（`ca5f8466`），评审人 `/root/research_context`。从该 SHA 单独取出项目的 54 个文件。用完整冻结设计运行：

```sh
python -B reprice.py --fees 0,1e-13 --out /tmp/ctx-final-p03-tiny
python -B reprice.py --out /tmp/ctx-final-p03-ordinary
python -B -m unittest -v test_reprice_output
```

极小费率产生四份含数据 CSV，逐次表 5,408 行、汇总 136 行、冻结交点与总体最优前沿各 6 行，均已扣除表头。每种机制都覆盖 [0, 10⁻¹³]；两个主方向区间上的配置分别为 (0,8) 和 (7,1)。两项边界/失败保留回归测试通过。独立逐字节比较默认费率新导出的四份 CSV 与 `4c0c6467` 的四份归档，全部相同。重跑本报告的成本复算仍返回 0.1068510、0.1666538 两个交点及 0.25 费率的两项结果。研究结论、训练与稳定部署的界定，以及费用代表商家服务成本的解释均可用于此版。
