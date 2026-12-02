# Threadletter · P10 · 登记前的历史提案；本槽位现已登记

负责人 /root/p10。为绘图仪版画作者把自己的字形网格转换为可重复印制的迷宫活字。编辑由 #/. 构成的字模或使用自绘样字、选种子与回环密度，生成按下笔顺序排列的毫米 SVG 及可核查的行程清单。用途是创作，实际制图工作流也有公开依据。

2026-12-01 实读的参照：

- vpype README (blob 59c4202d0c50bad041881dd08d59ac50984ef475) 的绘图优化示例把相邻线段合并再按抬笔距离排序，说明实体画笔的轨迹顺序直接影响工作流程。本项目的差异是由字模生成图，再在每个岛上连续行走。https://github.com/abey79/vpype/blob/master/README.md
- hersheytextjs README (blob 3c2f993b456d47fee2339aef14c25c02489e0834) 展示如何按 glyph 取得单线笔画与字宽、拼排文字。采用自绘网格，不复制字库。https://github.com/techninja/hersheytextjs/blob/master/README.md
- NetworkX euler.py (blob 2c308e380c774a6450d4ce275118ccffd65defaa) 区分 Euler 路径/回路和连通性，采用增广多重边和 Hierholzer 遍历的思路。项目将按连通岛输出独立路径、保留重走计数。https://github.com/networkx/networkx/blob/main/networkx/algorithms/euler.py

难点为既保持字模负空间又形成有变化的迷宫，以及为奇度节点配对、在不跨越字模空白的前提下走完所有边。与织物纹样、印刷叠色作品区别在于每个字形骨架有可检验的连续作画顺序。种子固定时输出确定，输入空字模、缺字、离散岛、单点、环和分支都要明确处理；对小图与穷举结果比对；SVG 与清单相互核对，导出实际渲染，实体绘图仪可用性需另行验证。默认方法为每个字模构建栅格图，种子生成迷宫和少量回环，再对每个岛求闭合巡检路线，记录原始边和增广边；对高奇度图显式报告近似策略。
