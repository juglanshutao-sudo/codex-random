# Observational data and ephemeris

Sesar, B., Ivezić, Ž., Grammer, S. H., et al. 2010, *The Astrophysical Journal* 708, 717–741. Table 1 contains SDSS Stripe 82 per-filter photometry. Table 2 provides fitted periods and epochs. Star 1013184 is an RRab. We retained every nonmissing u/g/r/i/z measurement from this one source, preserving its own time and uncertainty. [DOI and paper](https://doi.org/10.1088/0004-637X/708/1/717) · [CDS catalog description](https://cdsarc.cds.unistra.fr/viz-bin/ReadMe/J/ApJ/708/717?format=html&tex=true)

The numerical facts in the local Extended-layout derivative come from the authors' survey tables as mirrored by astroML-data at commit `869ca28294159d4c6302c1e63b9402bd54abf29f`. Credit SDSS and Sesar et al. when reusing the photometry. The project code license applies to the extractor and presentation. The survey and authors retain their rights in their data. [Pinned table directory](https://github.com/astroML/astroML-data/tree/869ca28294159d4c6302c1e63b9402bd54abf29f/datasets/S82_RRLyr) · [SDSS data use](https://www.sdss.org/collaboration/using_sdss/)

To reproduce from the two public tables, run these commands from the project root. The extractor validates the SHA-256 of both downloads before opening them.

```bash
base=https://raw.githubusercontent.com/astroML/astroML-data/869ca28294159d4c6302c1e63b9402bd54abf29f/datasets/S82_RRLyr
curl -fL "$base/table1.tar.gz" -o /tmp/s82-table1.tar.gz
curl -fL "$base/table2.dat.gz" -o /tmp/s82-table2.dat.gz
python3 examples/extract_sesar.py /tmp/s82-table1.tar.gz /tmp/s82-table2.dat.gz
```

Table 1 member `table1/1013184.dat` contains 60 visits. For each filter triplet, a magnitude of −99.99 denotes a missing measurement. Nine such triplets are excluded. Each local NOTES cell records its source visit row and filter. We change only numeric date representation from catalog MJD to JD by adding 2400000.5, retaining the catalog time convention. All bands share the Table 2 g-band maximum as phase zero, gE = 53640.291375469104 MJD (2453640.791375469104 JD); P = 0.614318300907 d. The local adaptation uses filter names SU/SG/SR/SI/SZ. It is intended for analysis; no AAVSO observer identity is assigned.

The separate boundaries.txt example is original, synthetic HJD test data with intentional limits, repeated phases, a different target and an unseen filter.
