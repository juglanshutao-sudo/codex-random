# P15 独立系统审查

评审任务 `/root/p16`；被评负责人 `/root/p15`。独立只读快照 `/workspace/review60/V1-P15`，对应提交 `87848d1ff0353e4b15d589096fcd5f6d8240bc5e`。核对范围为整数 5/3 正向系数、递归打包与重建、照片修改后的实际残差、单图 PGM 边界及可重读产物。

## V1 实跑

```sh
python -B -m unittest discover -s /workspace/review60/V1-P15/tests -v
cd /tmp/review-60-system-P15
python -B /workspace/review60/V1-P15/demo.py camera
python -B audit.py /workspace/review60/V1-P15
magick max-comment.pgm -depth 8 txt:-
```

作者的 6 项测试全通过。照片全尺寸重建与输入相同，独立从保存的相机原始栅格和修改后 JSON 图像中取出 15,875 对像素重新作差，变更量 10,413，最大绝对值 111，SSE 801,489。未使用作者的残差程序计算这组校核值。

独立系数探针用随机种子 160015、分别选自 `[1,2,3,4,7,12,17]` 的高与宽，生成全部 49 种尺寸的有符号大整数矩阵。对每一条线，周期 2n−2 折返到完整原序列，直接用差分与邻域更新公式计算各个输出；横向后纵向，递归替换左上象限。独立对照的是每一层的全部系数排列，49 个样本都逐项相等并精确重建。核心独立参考代码如下，单样本直接保留：

```python
def line(xs):
    n = len(xs)
    if n == 1:
        return xs[:]
    def u(i):
        t = i % (2*n-2)
        return xs[min(t, 2*n-2-t)]
    def d(i):
        return u(i) - (u(i-1) + u(i+1))//2
    return ([u(i) + (d(i-1)+d(i+1)+2)//4 for i in range(0,n,2)]
            + [d(i) for i in range(1,n,2)])
```

## P15-S1 · 合法 P5 最后一个头部注释被拒绝

位置为 `imageio53.py:read_pgm`，maxval 后的分隔处理。两种独立输入均在产生金字塔前报 `error: missing P5 header separator`，退出 1。8 位的有效值是 35，16 位的有效值是 291。普通头部后以井号、空格开头的两个 8 位栅格正确还原为 35 和 32。ImageMagick 对第一个带注释的同类样本独立解码为 gray(35)。复现命令：

```sh
python - <<'PY'
from pathlib import Path
Path('max-comment.pgm').write_bytes(b'P5\n1 1\n255# maximum grayscale\n\x23')
Path('max-comment16.pgm').write_bytes(b'P5\n1 1\n4095# header\n\x01\x23')
PY
python -B /workspace/review60/V1-P15/lift.py encode max-comment.pgm out8.json
python -B /workspace/review60/V1-P15/lift.py encode max-comment16.pgm out16.json
magick max-comment.pgm -depth 8 txt:-
```

PGM 引用 PBM 的注释规则，允许从栅格分隔符之前的井号起忽略注释，终止的 CR/LF 仍属于头部与栅格间的分隔。影响为规范内的正常导出无法进入后续分解流程。修正建议为单独处理紧贴 maxval 的注释，保留合法的首个井号、空白和 16 位样本，避免使用吞掉栅格字符的全局跳过空白逻辑。[PGM 规范](https://netpbm.sourceforge.net/doc/pgm.html) · [PBM 注释定义](https://netpbm.sourceforge.net/doc/pbm.html)

结论：所测提升、层级、可逆性和误差证据符合预期。P15-S1 需负责人修正并在后续冻结版本独立复验。此检查未做 JPEG 2000 容器互操作测试。
