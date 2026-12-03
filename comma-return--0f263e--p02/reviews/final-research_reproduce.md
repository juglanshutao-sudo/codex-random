# P02 独立终验 C

审核人 `/root/research_reproduce`。受审提交 `4c0c6467b4ec9f224993cef62df28582e9a6044a`。Python 3.12.14，所有运行均来自冻结子树的干净临时副本。

**结论。** 通过。原先关于曲首锚点的意见已关闭。

```sh
project=comma-return--0f263e--p02
scratch=$(mktemp -d)
git -C /workspace/lab-41 archive "4c0c6467:$project" | tar -xC "$scratch"
cd "$scratch"
python -B compass.py study --out run
python -B compass.py origins --out cuts
python -B compass.py render examples/bc-three.json --budget 8 --out audio
python -B verify.py
python -B verify_origins.py
python -B verify_listening.py
python -B reviews/reproduction/probe.py
echo '["C","C","C"]' > repeated.json
python -B compass.py render repeated.json --anchor-event 2 --budget 0 --out repeated
cmp repeated/fixed.wav repeated/adaptive.wav
```

九条主回路中有三条达标，原假设仍被拒绝。独立检查 126 份可行解和闭环证书，最大间隔 5.71441×10⁻⁸¢。BC-3 从 C 开始时降低 43.05170%，将 Dm 移到曲首并在其上重新定锚后，两解均为 7.64128703¢。全部 96 种切点若保持锚点，最大误差变化为 5.68434×10⁻¹⁴¢。四份主实验数据、两份切点输出和五份渲染输出均逐字节重现。

BC-3 的两个 WAV 均为单声道 16 位，22,050 Hz、176,400 帧。两张 CSV 各为 24 次起音。直接使用事件中的起止帧、频率以及公开的六个谐波和包络，以 NumPy 独立累加合成后与读取的 PCM 逐帧比较，两组最大采样差均为 0。作者检验从波形估计的最大音分误差为 0.0007652¢ 和 0.0010660¢。额外渲染连续三个 C 和弦、零预算、第二事件定锚，两法均只产生 3 次起音，持续 1.50 秒，两个 WAV 字节相同。音频可用来听取指定演奏条件下的解，尚无听众辨别实验。
