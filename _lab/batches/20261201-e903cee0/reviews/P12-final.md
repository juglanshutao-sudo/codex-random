# Fivefold Press corrected-edition acceptance

Project 20261201-e903cee0-P12. Independent reviewer /root/p15. Retested 3b5ed5d0ca9d569cd5a2aa2c1f60143becef26f1 against the pre-fix witness from the [V1 review](P12-independent.md). The project diff against the submitted SHA was empty. Python 3.12, Inkscape 1.4 and Poppler, Linux.

Issued `python press.py soundings /tmp/kerf-final-p12/witness --edge 5 --register 1 1`. The ground ledger still contains 2,001 rhombi and covers 37,856 mm². Kept only the paper and detail layers of the shipped command's real SVG and exported with Inkscape at 1782 px height. Independently compared that PNG to the two images preserved from the V1 investigation. The corrected image differs from V1 in 1,855 pixels above 10/255, with a maximum difference of 212/255. Compared with the two-millimetre-halo reference, its maximum channel difference is **exactly zero**. The omitted contour at the upper edge of the crop has been restored. Byte comparisons against all three V1 default ledgers passed.

```sh
python -m unittest -v
python press.py samara /tmp/kerf-final-p12/samara --films
python evidence/check_films.py /tmp/kerf-final-p12/samara
unzip -t editions/samara-films.zip
pdfinfo editions/three-studies.pdf
```

All six tests passed. Independently byte-compared all seven exported SVG positives and the manifest with their entries in the shipped ZIP. All eight matched. Recombining the seven native-rasterized inks over 728 × 832 art pixels gave mean absolute channel difference 0.050281/255, with 99.9813% of pixels within two levels per channel. Poppler confirmed three A4 pages. The crops, separable ink art and printable files pass within the digital scope. Physical screen exposure, registration tolerance and printed color remain unmeasured.
