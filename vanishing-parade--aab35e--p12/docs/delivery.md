# 少一把伞 · 交付与复验

平移上纸带后，伞队由六变五或七变六。锁住一笔，可在两站查出它转到了哪位旅人。

先看无标注队列盲数，再切换台站，沿同一笔追踪伞骨和人物的重新组合。

[演示或可用原件](../evidence/screens/desktop-quay-trace.png) · [验证材料](../print/quay-blank.svg) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。 浏览器打开 `http://127.0.0.1:8000/`。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

复验命令为 `node scripts/trace-mat.js`。依赖及可选工具见项目 README。

## 范围与评审

已对两套纸带的 401 笔、印刷文件和屏幕操作复验。实际剪贴、滑动手感和纸张形变尚待试制。

[作品与工具终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-works.md)。初轮记录见 [V1 评审](../../_lab/batches/20261202-aab35e60dc/reviews/p12-v1.md)。

## 立项依据

[MacTutor《Get off the earth puzzle》](https://mathshistory.st-andrews.ac.uk/Extras/Get_off_the_earth/) · [Cut-the-Knot《Disappearances à la Sam Loyd》](https://www.cut-the-knot.org/Curriculum/Games/Leprechauns.shtml) · [Wolfram MathWorld《Curry Triangle》](https://mathworld.wolfram.com/CurryTriangle.html)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
