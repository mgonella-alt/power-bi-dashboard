"""Clean UCI Online Retail II and write the star-schema tables used by the Power BI report
and the Chart.js live twin.

Source: Online Retail II, UCI Machine Learning Repository (Daqing Chen, 2019), CC BY 4.0,
https://archive.ics.uci.edu/dataset/502/online+retail+ii . The file used here is the single-CSV
copy in github.com/dsfsi/dsfsi-datasets (data/cos781/online_retail_II.csv.zip); its 1,067,371 rows
match the UCI documentation (525,461 rows for 2009-10 + 541,910 for 2010-11).

Run:  python analysis/clean_data.py path/to/online_retail_II.csv
Writes data/*.csv and data/sales_lines.csv.gz, and prints the cleaning log.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data"
OUT.mkdir(exist_ok=True)

SERVICE_CODES = {"POST", "DOT", "C2", "C3", "M", "D", "S", "BANK CHARGES", "ADJUST", "ADJUST2",
                 "AMAZONFEE", "B", "CRUK", "TEST001", "TEST002", "GIFT"}

# Keyword-derived product theme (first match wins). This is an analyst grouping, not a field in the source.
THEMES = [
    ("Christmas", r"CHRISTMAS|XMAS|ADVENT|SANTA|REINDEER|NATIVITY|SNOWFLAKE|BAUBLE"),
    ("Lighting & candles", r"LIGHT|CANDLE|LANTERN|T-LIGHT|TEALIGHT|LAMP"),
    ("Bags & storage", r"\bBAG\b|BAGS|TOTE|STORAGE|SHOPPER|BASKET|CASE\b|CASES\b|HAMPER|CRATE"),
    ("Kitchen & dining", r"CAKE|MUG|\bCUP|SAUCER|PLATE|BOWL|TEA|SPOON|KITCHEN|BAKING|JAR|LUNCH|NAPKIN|BOTTLE|CUTLERY|APRON|TRAY|COASTER|TIN\b|TINS\b|JUG|EGG|PANTRY|RECIPE|CHOPSTICK|BEAKER|PICNIC|POPCORN|SNACK|JAM |BREAD|COFFEE|COOKIE|BISCUIT|CHOCOLATE|SWEETHEART CERAMIC"),
    ("Cards, wrap & stationery", r"CARD|WRAP|PAPER|NOTEBOOK|\bPEN\b|PENCIL|STICKER|TAPE|RIBBON|ENVELOPE|CRAYON|CHALK|ERASER|NOTE|BOOK|STAMP|TISSUE|GIFT TAG|TAGS"),
    ("Toys, games & crafts", r"HARMONICA|PAINT SET|CLAY|DOMINOES|SKITTLES|SNAKES|BINGO|KNITTING|FELTCRAFT|FELT CRAFT|NESTING|SEWING|CRAFT|TOY|PARTY|BALLOON|GAME|DOLLY|DOLL|CHILDREN|CHILDS|KIDS|PLAYHOUSE|SPACEBOY|PUZZLE|SKIPPING|JIGSAW|TEDDY|BUNNY|CIRCUS|BLOCK"),
    ("Jewellery & accessories", r"NECKLACE|BRACELET|EARRING|RING\b|HAIR|PURSE|UMBRELLA|CHARM|BROOCH|DIAMANTE|BEAD|WALLET|SCARF|HANDBAG|KEYRING|KEY-RING|PASSPORT|GLOVES|HAT\b|\bFAN\b|HAND WARMER|LIP GLOSS|MIRROR COMPACT"),
    ("Garden & outdoor", r"GARDEN|PLANT|BIRD|WATERING|FLOWER POT|HERB|PARASOL|SEED"),
    ("Home decor", r"SIGN|FRAME|HEART|CUSHION|CLOCK|MIRROR|DOORMAT|HOOK|VASE|DECORATION|BUNTING|GARLAND|WREATH|ORNAMENT|DOORSTOP|WALL|DRAWER|CABINET|SHELF|CHANDELIER|FLOWER|THROW|QUILT|BLANKET|HANGING|PLAQUE|BELL|BOARD|TRINKET|COAT RACK|PEGS|DUCKS|PEARS|BIN\b"),
]


def theme(desc: str) -> str:
    d = str(desc).upper()
    for name, pat in THEMES:
        if re.search(pat, d):
            return name
    return "Other"


EU = {"Austria", "Belgium", "Cyprus", "Czech Republic", "Denmark", "EIRE", "Finland", "France", "Germany",
      "Greece", "Italy", "Lithuania", "Malta", "Netherlands", "Poland", "Portugal", "Spain", "Sweden",
      "European Community", "Channel Islands"}
EUROPE_OTHER = {"Iceland", "Norway", "Switzerland"}


def market(c: str) -> str:
    if c == "United Kingdom":
        return "UK"
    if c in EU or c in EUROPE_OTHER:
        return "Europe (non-UK)"
    if c == "Unspecified":
        return "Unspecified"
    return "Rest of world"


def main(src: str) -> None:
    log = {}
    d = pd.read_csv(src, dtype={"Invoice": str, "StockCode": str})
    log["rows_raw"] = len(d)
    dups = d.duplicated()
    log["exact_duplicates_removed"] = int(dups.sum())
    d = d[~dups].copy()
    d["InvoiceDate"] = pd.to_datetime(d["InvoiceDate"])
    d["StockCode"] = d["StockCode"].str.strip().str.upper()

    is_service = d["StockCode"].isin(SERVICE_CODES) | d["StockCode"].str.startswith("GIFT_")
    is_cancel = d["Invoice"].str.startswith("C")
    is_adjust = d["Invoice"].str.startswith("A")
    log["service_fee_postage_lines_excluded"] = int(is_service.sum())
    log["bad_debt_adjustment_invoices_excluded"] = int((is_adjust & ~is_service).sum())
    m = d[~is_service & ~is_adjust].copy()
    c = m["Invoice"].str.startswith("C")
    zero = m["Price"] <= 0
    log["zero_price_lines_excluded"] = int(zero.sum())
    m = m[~zero]
    c = m["Invoice"].str.startswith("C")
    stock_adj = (~c) & (m["Quantity"] <= 0)
    log["negative_qty_non_cancellation_lines_excluded"] = int(stock_adj.sum())
    m = m[~stock_adj].copy()
    c = m["Invoice"].str.startswith("C")
    m["Line Type"] = c.map({True: "Cancellation", False: "Sale"})
    m["Line Value"] = (m["Quantity"] * m["Price"]).round(2)
    m["Customer Key"] = m["Customer ID"].fillna(-1).astype(int)
    m["Date"] = m["InvoiceDate"].dt.date
    m["Hour"] = m["InvoiceDate"].dt.hour
    log["rows_in_fact"] = len(m)
    log["sale_lines"] = int((~c).sum())
    log["cancellation_lines"] = int(c.sum())
    log["guest_lines_share"] = round(float((m["Customer Key"] == -1).mean()), 4)

    fact = m.rename(columns={"Price": "Unit Price"})[
        ["Invoice", "Date", "Hour", "StockCode", "Customer Key", "Country", "Quantity", "Unit Price", "Line Value", "Line Type"]
    ]
    fact.to_csv(OUT / "sales_lines.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})

    # Product: most frequent description per code on sale lines
    sales = m[m["Line Type"] == "Sale"]
    desc = (m.dropna(subset=["Description"]).groupby(["StockCode", "Description"]).size()
            .reset_index(name="n").sort_values(["StockCode", "n"], ascending=[True, False])
            .drop_duplicates("StockCode"))
    prod = pd.DataFrame({"StockCode": sorted(m["StockCode"].unique())}).merge(
        desc[["StockCode", "Description"]], how="left")
    prod["Description"] = prod["Description"].fillna("(no description)").str.strip()
    prod["Theme"] = prod["Description"].map(theme)
    prod = prod.rename(columns={"Description": "Product"})
    prod.to_csv(OUT / "products.csv", index=False)

    # Customer: home country = country of most sale lines; first order month = cohort
    known = sales[sales["Customer Key"] != -1]
    home = (known.groupby(["Customer Key", "Country"]).size().reset_index(name="n")
            .sort_values(["Customer Key", "n"], ascending=[True, False]).drop_duplicates("Customer Key"))
    first = known.groupby("Customer Key")["InvoiceDate"].min().dt.to_period("M").dt.to_timestamp()
    cust = home[["Customer Key", "Country"]].rename(columns={"Country": "Home Country"})
    cust["First Order Month"] = cust["Customer Key"].map(first).dt.date
    allkeys = pd.DataFrame({"Customer Key": sorted(m["Customer Key"].unique())})
    cust = allkeys.merge(cust, how="left")
    cust["Customer"] = cust["Customer Key"].map(lambda k: "Guest (no customer ID)" if k == -1 else f"Customer {k}")
    cust["Customer Type"] = cust["Customer Key"].map(lambda k: "Guest" if k == -1 else "Registered")
    cust["Home Country"] = cust["Home Country"].fillna("Unknown")
    cust["Cohort Year"] = pd.to_datetime(cust["First Order Month"]).dt.year.astype("Int64")
    cust = cust[["Customer Key", "Customer", "Customer Type", "Home Country", "First Order Month", "Cohort Year"]]
    cust.to_csv(OUT / "customers.csv", index=False)

    ctry = pd.DataFrame({"Country": sorted(m["Country"].unique())})
    ctry["Market"] = ctry["Country"].map(market)
    ctry.to_csv(OUT / "countries.csv", index=False)

    dates = pd.DataFrame({"Date": pd.date_range("2009-12-01", "2011-12-31", freq="D")})
    dates["Year"] = dates.Date.dt.year
    dates["Quarter"] = "Q" + dates.Date.dt.quarter.astype(str)
    dates["Month No"] = dates.Date.dt.month
    dates["Month"] = dates.Date.dt.strftime("%b")
    dates["Year Month"] = dates.Date.dt.strftime("%Y-%m")
    dates["Weekday No"] = dates.Date.dt.weekday + 1
    dates["Weekday"] = dates.Date.dt.strftime("%a")
    dates["Date"] = dates.Date.dt.date
    dates.to_csv(OUT / "dates.csv", index=False)

    pd.Series(log).to_csv(OUT / "cleaning_log.csv", header=["value"], index_label="step")
    for k, v in log.items():
        print(f"{k}: {v}")
    print(prod["Theme"].value_counts())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "online_retail_II.csv")
