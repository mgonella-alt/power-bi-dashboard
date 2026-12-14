"""Rebuild the live dashboard (index.html) from the tables in ../data.
Full pipeline:
  python analysis/clean_data.py path/to/online_retail_II.csv   # raw CSV -> data/ (star schema)
  python analysis/build.py                                     # data/ -> index.html
  python analysis/make_pbip.py "C:\\path\\to\\data"              # data/ -> powerbi/ (TMDL + PBIR)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import dash, p_powerbi

spec = p_powerbi.spec()
out = Path(__file__).resolve().parent.parent / "index.html"
dash.render(spec, out)
print("Wrote", out)
for x in spec["insights"]:
    print(" -", x)
