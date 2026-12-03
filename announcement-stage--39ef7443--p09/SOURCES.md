# 选题依据与参照

场景观察：在泥孩谜题中，角色的沉默本身会改变下一轮的知识。动态认知逻辑中也有依赖前句的多轮对话。课堂作者若逐句检查自然语言稿，尤其容易混淆同轮报告与先后报告。前两句来自下列公开材料，最后一点是对使用场景的推断；本项目未做教师访谈。输入示例为自编舞台改写。

| 实际查阅的参照 | 采用的能力 | 本项目的取舍 |
|---|---|---|
| Stanford Encyclopedia of Philosophy, *Dynamic Epistemic Logic* | 公开宣告诱导子模型；在可达世界上解释知识。轮前求值能处理宣告后变假的句子。 | 限于由观测键确定的有限 S5；每次更新保留原世界编号，便于作者比较角色卡。 |
| van Ditmarsch、Ruan、Verbrugge, *Sum and Product in Dynamic Epistemic Logic* | 多轮谜题的后一句随先前公布的无知而改变真假。 | 原创灯与帘两种剧目；增加删除原句和自动找最短台词，未重建和积数谜题的完整模型。 |
| SMCDEL 项目文档与泥孩可执行例 | 逐个角色描述可见事实；多人同声表达无知应打包成一次更新。 | 显式列举世界并打印反例，便于逐轮读稿。SMCDEL 另支持符号模型与更广的动态逻辑。 |

原始材料：[Stanford Encyclopedia](https://plato.stanford.edu/entries/dynamic-epistemic/) · [和与积论文](https://www.cs.otago.ac.nz/staffpriv/hans/sumpro/sumandproduct06.pdf) · [SMCDEL](https://github.com/jrclogic/SMCDEL)
