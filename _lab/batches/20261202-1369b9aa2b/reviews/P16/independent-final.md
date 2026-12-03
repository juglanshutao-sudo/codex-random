# P16 · 冻结版本独立终验

评审人 /root/replicate，未参与项目实现。冻结提交 `722feec61a9c017829e3d4df7e7c496db0e52a5a`，项目树 `98311029ed81e044b8730fdc93acc48c7cdabef6`。Linux 6.18.64 x86_64、CPython 3.12.14、mpmath 1.3.0。

**结论。** [V1 评审](root-v1.md)的输出覆盖和部分失败均已修复。历史回执配新证明可隔离重算，独立解析曲线的量化误差界与存在性分类通过。另外发现小尺度水平曲线的 SVG 会显示为单点，影响图稿核对，详见下文。

- **发布故障。** 依次测试 SVG 和 JSON 同名、proof 与输入为硬链接、proof 指向 SVG 的符号链接、第三个目的地缺父目录，均退出 2，保留源文件和旧图。另在真实 CLI 入口注入第三次替换失败，此前 SVG 已被替换，新 JSON 已安装。退出 2 后原 SVG 和旧 proof 字节一致，新 JSON 已移除，各输出目录无暂存或锁残留。覆盖范围为程序运行中可报告的普通 I/O 错误。
- **旧回执核验。** 从 V1 提交 `6835a929a36601926883e9ddea3295e0d96b9bbc` 直接读取示例回执，SHA-256 为 `c07ee161769235fbcbd0fb8fa832b298eb18f09ad06e9f040afac4fa6ebfb901`。从冻结 CLI 为该源文件新生成 1,608 字节证明。独立目录仅有原稿、历史回执、新证明及 audit.py，运行 Python 的 `-I -S` 模式得到 378 叶、9 站验证成功。分别改动参数上界、总长下界、越界状态、初始划分、源文件末尾空白，5 次均退出 2，各自报告相应字段或错误。
- **有解析弧长的平面曲线。** 构造 C(t)=k(3t−t³,3t²)，速度为 3k(1+t²)，故真里程为 k(3t+t³)。首尾各接一段零长曲线。在 k=10⁻²⁸、1、10²⁸ 上以绝对容差 k/256、预算 3 和 4096 分别运行。用精确有理数检查六组、共 48 项的总长、已知参数与位置包含关系、见证真前缀和残差、重复站、正负越界及前后整段零长参数区间。预算充足的三组均得到 72 叶，并为所有内部站确证。精确尾站的总长下界仍低于目标，程序诚实报告存在性未定。
- **显示缺陷。** 复核上轮的水平三次段 x=8kt³，k=1 和 k=10⁻²⁸ 都在站距 k 得到真参数 [1/2,1/2]，端点和越界状态亦正确。正常尺度的 SVG 三个圈中心 x 为 35、112.5、655；微小尺度三个 x 均变成 35，路径所有横坐标也均为 35。绘图函数将零高度按 1 参与适配比例。应只让非零轴限制缩放，并给全零路径保留回退值，随后验证纯水平与纯垂直路径的图面跨度。
- **原有检验。** 三组 unittest 共 18 项全部通过。50 位积分对照的运行结果与 evidence/v1-reference.json 逐字节一致，SHA-256 为 `c269ee233f94b78468b0ad0708d9541ef5bea4dc69b53462ecfacf8d80f97fb1`。

## 复跑

从仓库根目录运行，另存的 [独立程序](independent-final-check.py) 与 [运行记录](independent-final-output.txt) 同在本目录。

```sh
repo="$PWD"
review="$repo/_lab/batches/20261202-1369b9aa2b/reviews/P16"
d=$(mktemp -d)
git archive 98311029ed81e044b8730fdc93acc48c7cdabef6 | tar xf - -C "$d"
cd "$d"
python3 -B -m unittest -v test_cli test_outputs test_audit
python3 -B verify.py > regenerated.json
cmp regenerated.json evidence/v1-reference.json
python3 -B "$review/independent-final-check.py" "$repo"
```
