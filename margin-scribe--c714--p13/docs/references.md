# Sources and reuse

Inspected 2026-12-01. The corpus and schema demonstrate an established layout-labeling workflow. They do not establish demand for this particular CLI.

* OCR-D's *Marginalia* guideline distinguishes printed side notes from handwritten annotations, which enter its GraphicRegion vocabulary. The two marked-up teaching images clarify that distinction. Highlighting, arrows and guide labels could leak roles into a classifier, so the training set uses original corpus scans. [Guideline and examples](https://github.com/OCR-D/gt-guidelines/blob/a4369b1a61ca1f0bae7b4b39fc8a84e5f3e33954/en/trans/lyMarginalie.dita)
* OCR-D's *Page Regions* asks ground-truth producers to localize individually delimitable blocks. That supports region review in context. It does not provide a predictor or prescribe the model's support threshold. [Page Regions](https://github.com/OCR-D/gt-guidelines/blob/a4369b1a61ca1f0bae7b4b39fc8a84e5f3e33954/en/trans/lyTextregionen.dita)
* OCR-D's ground-truth corpus supplies real scans and PAGE annotations, based on Deutsches Textarchiv data. Its metadata describes 217 pages, 6,609 lines and several languages. Our six-page selection maps two region roles to individual lines. It cannot test performance on manuscripts, text detection or all corpus roles. [Corpus and credits](https://github.com/OCR-D/gt_structure_text/tree/379f597a8dada882e6c2e4f509dbf9fdf2ebffa1)
* PRImA's PAGE XML schema separates TextRegion, TextLine and Coords and provides the broader text type vocabulary. The source annotations use the 2019-07-15 namespace. Our CSV drops reading order, polygons, text transcriptions and all roles except paragraph and marginalia. [PAGE specification](https://github.com/PRImA-Research-Lab/PAGE-XML/blob/master/pagecontent/schema/pagecontent.xsd)

## Attribution

Page scans and line labels originate in OCR-D Ground Truth text and structure corpus, Deutsches Textarchiv and the holding institutions listed in each volume's METS. OCR-D releases the corpus under CC BY-SA 4.0. METS rights records for all three selected volumes also link a Public Domain Mark for historical reproductions. The repository's declared CC BY-SA 4.0 applies to the included dataset adaptations, model, crop exports and review examples. Preserve attribution and license when redistributing them. Full license text is included in sample/LICENSE-CC-BY-SA-4.0.txt. [Corpus license](https://github.com/OCR-D/gt_structure_text/blob/379f597a8dada882e6c2e4f509dbf9fdf2ebffa1/LICENSE.md)

| Volume | Selected images | Source catalog and digitization credits |
|---|---|---|
| Leon Battista Alberti, *De pictura*, 1540 | 0008, 0009 | [METS](https://github.com/OCR-D/gt_structure_text/blob/379f597a8dada882e6c2e4f509dbf9fdf2ebffa1/data/alberti_pictura_1540/mets.xml) |
| Gottfried Arnold, *Ketzerhistorie*, 1699 | 0114, 0115 | [METS](https://github.com/OCR-D/gt_structure_text/blob/379f597a8dada882e6c2e4f509dbf9fdf2ebffa1/data/arnold_ketzerhistorie01_1699/mets.xml) |
| Johann Georg Estor, *Rechtsgelehrsamkeit*, 1758 | 0117, 0819 | [METS](https://github.com/OCR-D/gt_structure_text/blob/379f597a8dada882e6c2e4f509dbf9fdf2ebffa1/data/estor_rechtsgelehrsamkeit02_1758/mets.xml) |

The rebuild script converts TIFF to grayscale JPEG at 800 pixels wide and scales PAGE polygons into enclosing integer rectangles. sample/sources.json supplies per-page upstream file URLs, original dimensions and SHA-256 digests. Scores, review decisions and analysis are additions made in this project. No transcribed text or teaching-image overlays enter the model. The MIT license covers the original program and tests.

## Practitioner requests reviewed 2026-12-02

In Kraken issue 314 (2022), a practitioner described marking paragraphs on eight sample pages and asked how to improve two-column and marginalia segmentation with a trained model and sample PAGE XML. This supports the specific need to distinguish side material in complex pages. Their larger goal included OCR recognition. Margin Scribe delivers line-role review after the operator separates the columns and supplies pitch or existing boxes. [Kraken #314](https://github.com/mittagessen/kraken/issues/314)

In LAYPA issue 30 (2024), an eScriptorium user described labeled region types reverting to generic Text after training and applying a segmentation model. They asked how to preserve categories such as Commentary and Main. Margin Scribe keeps the original predicted role and the explicit editor decision in its local JSON export. It supports two roles and does not round-trip eScriptorium or full PAGE structure. These two individual reports document adjacent workflow needs and provide no adoption or market-size estimate. [LAYPA #30](https://github.com/stefanklut/laypa/issues/30)
