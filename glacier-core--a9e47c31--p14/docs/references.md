# Where the teaching workflow comes from

The intended reader is a student or instructor testing how a snow column can get denser while retaining the deposited water mass. Three working references informed the design.

| Reference | What practitioners do | How to compare this exercise |
| --- | --- | --- |
| [Herron & Langway, *Firn Densification: An Empirical Model* (1980)](https://www.cambridge.org/core/journals/journal-of-glaciology/article/firn-densification-an-empirical-model/C9A2B038004A938670B689A6DAE6D89E) | Use observed firn densities to parameterize densification in stages, with different accumulation dependences above and below a density threshold. | Our exponential law acts on excess pore volume. Its prescribed annual coefficient serves a classroom experiment. A field application would require site data, a constitutive law, and calibration. |
| [Stevens et al., *The Community Firn Model* (2020)](https://gmd.copernicus.org/articles/13/4355/2020/) and [CFM output documentation](https://communityfirnmodel.readthedocs.io/en/latest/running/outputs.html) | Drive a column with climate histories and output depth, density, age and integrated firn-air/compaction diagnostics. | Export the same basic physical quantities with explicit units in two small CSVs so that a student can audit a single row by hand. CFM has many choices of physics and many more state variables. |
| [Sinnl et al., *GICC21* (2022)](https://cp.copernicus.org/articles/18/1125/2022/) | Use multi-core alignment and annual markers to establish a chronology, examining disturbances, disagreements and counting uncertainty. | Here the input year labels supply the chronology. A zero-accumulation year removes material from the record of time. The depth query reports separate intervals on either side of a hiatus. No measured proxies, confidence intervals, gas ages or dating claims enter this model. |

The Drift Ridge CSV is a fictional teaching scenario. The years, densities, rates and accumulation were chosen to create an interpretable section through variable layers. No observations from these publications were imported.
