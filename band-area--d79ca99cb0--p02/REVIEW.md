# 波数间距与红外谱带面积 · 审查与复现

负责人 `/root/p02`。首个完整版本 [71a44237c](https://github.com/juglanshutao-sudo/codex-random/commit/71a44237c34381b7a9f9c4373ba5ec2185fd9843)，终验产品版本 [b725d03af](https://github.com/juglanshutao-sudo/codex-random/commit/b725d03af589298e81cd3f30316ee006ad3b3f53)。

波数等距重采样对边缘峰有益，对重叠峰也可能放大面积误差。V4 经三种平滑参数及微弱扰动复核，保留了公开的胜负结果。

[运行与依赖](README.md) · [研究参照和取舍](README.md) · [迭代与验证](README.md) · [可体验成果](sensitivity/summary.csv)

预设问题的结论为**仅部分获得支持**。适用条件和反例见研究记录。

## 初次独立审查

- [方法与实现 · science_code](../_lab/batches/20261202-d79ca99cb0/reviews/v1/P02-science_code.md)
- [研究问题与已有工作 · science_methods](../_lab/batches/20261202-d79ca99cb0/reviews/v1/P02-science_methods.md)
- [复现与反例 · science_repro](../_lab/batches/20261202-d79ca99cb0/reviews/v1/P02-science_repro.md)

## 独立复验

- [方法与实现 · science_code · V3](../_lab/batches/20261202-d79ca99cb0/reviews/final/P02-science_code.md)
- [研究问题与已有工作 · science_methods · V3](../_lab/batches/20261202-d79ca99cb0/reviews/final/P02-science_methods.md)
- [复现与反例 · science_repro · V3](../_lab/batches/20261202-d79ca99cb0/reviews/final/P02-science_repro.md)
- [方法与实现 · science_code · V4](../_lab/batches/20261202-d79ca99cb0/reviews/final/P02-v4-science_code.md)
- [研究问题与已有工作 · science_methods · V4](../_lab/batches/20261202-d79ca99cb0/reviews/final/P02-v4-science_methods.md)
- [复现与反例 · science_repro · V4](../_lab/batches/20261202-d79ca99cb0/reviews/final/P02-v4-science_repro.md)
