# 交班 · 交付与复验

两人共用一支铅笔，按六段舞谱交接。静音舞台并排显示当前拍位与纸谱动作起拍。

先照八格练习卡走一次半拍交接，再选取两拍共握段，对照静音舞台。

[演示或可用原件](../evidence/v3/paper-practice.pdf) · [验证材料](../evidence/v3/guide-short.png) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。 浏览器打开 `http://127.0.0.1:8000/`。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

复验命令为 `node scripts/stage-regression.cjs`。依赖及可选工具见项目 README。

## 范围与评审

已核网页节拍、触点、短段练习与打印输出。两人实地排练、桌面尺寸和主观听感尚待验证。

[舞谱与界面终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-p11.md)。初轮记录见 [V1 评审](../../_lab/batches/20261202-aab35e60dc/reviews/p11-v1-functional.md)。

## 立项依据

[Yvonne Rainer《Hand Movie》](https://www.moma.org/collection/works/125928) · [Thierry De Mey《Musique de tables》](https://brahms.ircam.fr/en/works/work/7639/) · [Burrows、Fargion《Both Sitting Duet》访谈](https://sceneweb.no/en/production/9617/Both_Sitting%20Duet)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
