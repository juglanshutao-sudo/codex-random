# P03 · V4 文献与结论终审

独立评审 P09。通过。最近根间距和最坏例已能从正式命令重放。运行 case --brief examples/worst.json 得初始最近间距 1/128、最左根相对误差上界 3.4994492890680、全程 3 个简单实根。运行 nearby-events.json 得两个不同的二重碰撞参数及三个开段的内部有理见证点，配对范围标为 endpoint_order_only。README 把 224 个全程顺序获证的案例与另 64 个碰撞案例区分开，并明确共轭区间只给实根计数及碰撞位置，未测复根坐标。

结论限于给定二、三次族、幂基扰动与有限网格。条件性教材支持简单根的一阶灵敏度，SymPy 文档支持隔离策略；1/m 指数和二次判别式临界点都有解析解释。研究贡献的范围表述恰当。[Driscoll 与 Braun](https://fncbook.com/conditioning/) · [SymPy 根求解指南](https://docs.sympy.org/latest/guides/solving/find-roots-polynomial.html)

## 本次核查的 SHA-256

```text
7f2ea313751e55d9888c71bae2893e07d5927b08c280615e0da70ab8709e9f34  README.md
b7cf95b13c5b6b225148f69eb3b475620afc51b9221dbb2023658b0438802b1a  protocol.md
4e08ca639febbc2f0011b0349ea2219d888cada2aa042565bf039f3f173c0b3f  rootlab.py
5f7696df7de88ba959cfef7f5d025dc51565a15ee00973a4d3dd57fb10c85171  examples/worst.json
9af84788fbfac237280015a6ed5b49505dac6fd4f95bc3de6acf4e2ea2fb1b1b  examples/nearby-events.json
```
