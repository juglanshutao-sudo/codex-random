# 图书发行地域声明核对 · 交付与复验

逐国展开出版社权利声明，同时标出缺记录号、重复记录号及排他与非排他冲突。

打开离线报告，在待修项间跳转；重新生成混合目录可检查三份导出的逐行对应。

[演示或可用原件](../docs/evidence/review-390.png) · [验证材料](../report.html) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。

```sh
python3 rights.py audit examples/03-conflict.xml examples/mixed/atlantic.xml examples/mixed/pacific.xml --countries CA,NZ --out mixed-report
```

生成后在浏览器打开 `mixed-report/review.html`。

复验命令为 `python3 -m unittest discover -s tests -v`。依赖及可选工具见项目 README。

## 范围与评审

核对整国层面的 ONIX 出版声明。价格、合同、履约、时间与渠道限制均未进入该判定。

[实用软件终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-practical.md)。初轮记录见 [V1 评审](../../_lab/batches/20261202-aab35e60dc/reviews/practical-v1.md)。

## 立项依据

BookNet Canada 的出版说明给出同一 ISBN 同时声明排他与非排他地域权的实例。 [需求来源](https://booknetcanada.ca/blog/2015/08/17/onix-21-to-30-sales-rights/)

[Google Play Books Partner Center](https://support.google.com/books/partner/answer/6374180?hl=en-GB) · [Kobo Content Operations](https://kobocontentoperations.zendesk.com/hc/en-us/articles/23350305230875-Sales-Rights) · [De Marque Cantook Edition](https://confluence.demarque.com/confluence/cantook-edition/en/gerer-votre-catalogue/ajouter-des-publications/ajouter-des-publications-par-importation/importer-des-metadonnees-en-format-onix-3-0)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
