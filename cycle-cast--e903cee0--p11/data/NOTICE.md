# Data attribution and transformation

Hadi Fanaee-T (2013), *Bike Sharing*, UCI Machine Learning Repository, DOI 10.24432/C5W894. UCI distributes these Capital Bikeshare hourly and daily aggregates under Creative Commons Attribution 4.0 International. The source covers 2011–2012. [Dataset and citation](https://doi.org/10.24432/C5W894) · [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/)

The included hourly.csv.gz is an adaptation of hour.csv. prepare.py joins dteday and hr into a local calendar-hour label, retains cnt as count, drops all other fields and gzips the CSV. It preserves source row order, recorded counts and absent hours. The source variables casual and registered sum to cnt and would reveal the target. Observed counts represent completed rentals and can differ from latent demand when bikes are unavailable.

To regenerate from the [official archive](https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip), download it as bike.zip, verify its SHA-256, then run from the project root:

```sh
sha256sum bike.zip
python data/prepare.py bike.zip /tmp/cycle-hourly.csv.gz
gzip -dc /tmp/cycle-hourly.csv.gz | sha256sum
```

Original archive SHA-256: b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401. Use the digest of the uncompressed CSV to avoid differences across gzip implementations.
7d9e4f95e4fe0ad5e193e47bc77747bcd86c67b106fe4f3ea50612163e8dd060  -
