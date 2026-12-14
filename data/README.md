# Data

Cleaned star-schema tables built by `analysis/clean_data.py` from **Online Retail II** (UCI Machine Learning Repository, Daqing Chen 2019, CC BY 4.0, https://archive.ics.uci.edu/dataset/502/online+retail+ii). The single-CSV copy used came from github.com/dsfsi/dsfsi-datasets (`data/cos781/online_retail_II.csv.zip`), retrieved 14 Dec 2026; its 1,067,371 rows match UCI's documented total.

| File | Table | Rows |
|---|---|---|
| sales_lines.csv.gz | Sales (fact): one row per merchandise invoice line | 1,021,272 |
| products.csv | Product | one per stock code |
| customers.csv | Customer (key -1 = Guest, no customer ID) | one per customer |
| countries.csv | Country and market | 43 |
| dates.csv | Date, 1 Dec 2009 to 31 Dec 2011 | 761 |
| cleaning_log.csv | Rows removed at each cleaning step | |

The raw 95 MB CSV is not committed (GitHub limit); download it from UCI to rerun the cleaning.
