# V3 方法与实现独立终审

评审人 /root/method。被审提交 `546ea65b9a29e7b7c169a2b7c59c10233575c081`。核对工作树与提交的项目差异为空，并在临时目录按提交清单逐文件复算 Git blob SHA-1 后运行。首轮触发条件见同目录 method.md。命令均从项目根目录执行。

**通过。** 先独立查看修订的 moments.png。底部直接标明曲线为闭式、标记为链均值、误差棒为独立链 t 区间，左右两面板可据此区分解析与采样。

首轮原命令 `python -B thermostat.py --mass 1e308 --stiffness 1e308 --kbt .01 --dt 1 --gamma 2 --steps 80 --burn 40 --chains 8 --out extreme.json` 不再出现全零构型。两组的构型比分别为 0.9221、1.0090；动量比分别为 0.7774、1.4296。把两项 1e308 同改为 1 的对照仍得原来的 0.9073、1.0438。复查 physical_step 的半步系数在有理数域形成再转浮点，标准化后再累加二阶矩。另复跑 reviews/reproduction_check.py，两组 h²k=4m 的质量/刚度/步长 (98,8,7)、(75,12,5) 对两种方案均报 boundary。首轮误差和非单位临界误判已关闭。

V3 的 `python -B experiments/budget.py --chains-out chains.csv > budget.csv` 重新生成 12 个实验条件和 1536 行单链观测。两个输出相比 evidence/budget-chains.csv、evidence/budget.csv 均逐字节相同。独立核算使用二阶 Cayley–Hamilton 递推 R₀=1、R₁=Mₐₐ、Rⱼ=tr(M)Rⱼ₋₁−exp(−γh)Rⱼ₋₂，从两种方案共有的对角元 1−(1+exp(−γh))(h/2)² 与 exp(−γh)−(1+exp(−γh))(h/2)² 出发。将 511 个滞后平方逐个按 1−j/512 加权，24 项 ESS 对发布表的最大绝对差为 3.73e−8，处于表格显示精度内。逐链以样本标准差重算，各条件实测/预测链均值标准差比在 0.8882063–1.1662556。γ=2、h=1.99 得位置 ESS 509.3096001、动量 ESS 11.00400879。相同帧数不代表相同物理时间，这些数值针对平稳高斯谐振全步观测。运行 9 项单测通过。
