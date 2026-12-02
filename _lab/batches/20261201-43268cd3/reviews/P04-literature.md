# P04 问题与文献独立核查

评审人为 P08 负责人 /root/p08，同一模型家族的独立代理，未参与 P04 设计、实现或数据生成。核对了指定快照中所有文件与 bcc9bc846dfbd8d5676c0ec60518d8e2e01fffc5 的字节。评审范围是问题、参照、先定判据及对应结果。

**范围内支持。** 这里测的是 24 个信息位、两个尾位、(7,5) 码和 AWGN 在三种 Eb/N0 上的配对误帧率。保留幅值下的 ML 接收器是成熟机制，有限条件下正反离例的可重复计数是本项目实际交付。并无普适的 dB 增益或新算法结论。

- Git 历史中 98d7fe0 的项目树只有 PROTOCOL.md。bcc9bc8 加入译码器和数据，协议没有变化。可验证协议先于提交结果；Git 顺序不能证明未提交的本地活动时间。
- MIT 第 3–5 页列出的生成式、起始状态及例子 011100 → 00 11 01 10 01 11 与本地测试一致。Komm 的 API 明确要求终止码，区分位与 L 值。在本试验的等方差 BPSK 中 L 值正比于接收电压。scikit-dsp-comm 的软判实验用有限量化并用不同停止准则，与本实验连续幅值和固定帧数确有差别。三份均查阅原作者文档；没有调用二者的库来产生结果。[MIT 讲义](https://ocw.mit.edu/courses/6-02-introduction-to-eecs-ii-digital-communication-systems-fall-2012/f398fa4a366439301b3d17e45e028952_MIT6_02F12_lec07.pdf) · [Komm](https://komm.dev/ref/ViterbiDecoder/) · [scikit-dsp-comm](https://scikit-dsp-comm.readthedocs.io/en/latest/nb_examples/Convolutional_Codes.html)
- 实行协议固定的 0/2/4 dB、每点 8×256 帧、以 24/52 计算有效码率。运行以下命令，6 个测试通过；三张 CSV 均逐字节相同。将离例数输入独立的 scipy.stats.binomtest 单侧 greater 检验，得到 3.573e-118、3.468e-155、6.507e-65，均低于 0.05/3。进一步从分种子表重算，三个条件中各 8 个种子的硬减软 FER 差值区间依次为 21.48–29.69、27.34–33.59、9.38–13.28 个百分点。这是样本间范围，并非置信区间。
- 可改进之处：主结果在三点全通过，但消费者可能还想知道两个译码器中间的有限量化级数表现。可以做带预先阈值的探索性扩展，保留这次预注册的主判断。这里未审核硬件、其他码长及信道模型。

```sh
python3 -B -m unittest -v
python3 -B experiment.py run --out /tmp/p08-review-p04-replica
for f in frames seeds summary; do cmp "evidence/$f.csv" "/tmp/p08-review-p04-replica/$f.csv"; done
```

逐帧表 SHA-256 为 5d63ba153afb9830ac2ffadcc500513666010940f72b2c267fde1e2fb0001f15。评审环境为 Linux、CPython 3.12.14。
