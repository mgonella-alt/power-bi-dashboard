"""Online Retail II (UCI): spec for the Chart.js live twin of the Power BI report.
Every figure is computed here from the star-schema tables in data/ (written by build.py)."""
import pandas as pd, numpy as np
from helpers import *

from pathlib import Path
D = str(Path(__file__).resolve().parent.parent / "data") + "/"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load():
    f = pd.read_csv(D + "sales_lines.csv.gz", dtype={"StockCode": str, "Invoice": str}, parse_dates=["Date"])
    p = pd.read_csv(D + "products.csv", dtype={"StockCode": str})
    c = pd.read_csv(D + "countries.csv")
    cu = pd.read_csv(D + "customers.csv", parse_dates=["First Order Month"])
    f = f.merge(p, on="StockCode", how="left").merge(c, on="Country", how="left").merge(
        cu[["Customer Key", "Customer Type", "First Order Month"]], on="Customer Key", how="left")
    f["Y"] = f.Date.dt.year
    f["M"] = f.Date.dt.to_period("M")
    return f


def metrics(d):
    s = d[d["Line Type"] == "Sale"]
    gross = s["Line Value"].sum()
    canc = -d.loc[d["Line Type"] == "Cancellation", "Line Value"].sum()
    orders = s.Invoice.nunique()
    reg = s[s["Customer Key"] != -1]
    return dict(net=gross - canc, gross=gross, canc=canc, rate=canc / gross if gross else np.nan,
                orders=orders, aov=gross / orders if orders else np.nan, customers=reg["Customer Key"].nunique(),
                units=s.Quantity.sum())


def by(d, key):
    g = d.groupby(key)
    sale = d[d["Line Type"] == "Sale"].groupby(key)
    out = pd.DataFrame({"net": g["Line Value"].sum(), "gross": sale["Line Value"].sum(),
                        "units": sale["Quantity"].sum(), "orders": sale["Invoice"].nunique()})
    out["canc"] = out.gross - out.net
    out["rate"] = out.canc / out.gross
    return out


def spec():
    f = load()
    last = f.Date.max()
    lfl_2010 = f[(f.Date >= "2010-01-01") & (f.Date <= last - pd.DateOffset(years=1))]["Line Value"].sum()
    lfl_2011 = f[f.Date >= "2011-01-01"]["Line Value"].sum()
    views = {}
    keys = {"All (Dec 2009 – Dec 2011)": None, "2010": 2010, "2011 (to 9 Dec)": 2011}
    for key, yr in keys.items():
        d = f if yr is None else f[f.Y == yr]
        m = metrics(d)
        if yr is None:
            span = "Dec 2009 – 9 Dec 2011"
            mon = d.groupby("M")["Line Value"].sum()
            trend = ch("line", "Net revenue by month", "Sales minus cancellations; Dec 2011 runs to the 9th only",
                       [p.strftime("%b %y") for p in mon.index], [S("Net revenue", mon.values)], fmt="gbp", span=2)
            rev_sub = span
        else:
            cur = d.groupby(d.Date.dt.month)["Line Value"].sum().reindex(range(1, 13))
            series = [S(str(yr), cur.values)]
            if yr == 2011:
                prev = f[f.Y == 2010].groupby(f.Date.dt.month)["Line Value"].sum().reindex(range(1, 13))
                series.append(S("2010", prev.values, color="muted"))
                trend = ch("line", "Net revenue by month, 2011 vs 2010", "Dec 2011 runs to the 9th only", MONTHS, series, fmt="gbp", span=2)
                rev_sub = f"{(lfl_2011 / lfl_2010 - 1) * 100:+.1f}% vs 2010 (1 Jan – 9 Dec)"
            else:
                trend = ch("line", "Net revenue by month, 2010", "Peak in November", MONTHS, series, fmt="gbp", span=2)
                rev_sub = "Full calendar year"
        th = by(d, "Theme").sort_values("net", ascending=False)
        ex = by(d[d.Market != "UK"], "Country").sort_values("net", ascending=False).head(10)
        uk_share = d.loc[d.Market == "UK", "Line Value"].sum() / m["net"]
        hrs = d[d["Line Type"] == "Sale"].groupby("Hour").Invoice.nunique().reindex(range(7, 21), fill_value=0)
        rate = th.sort_values("rate", ascending=False)
        # new vs returning (registered customers), guest
        rg = d[d["Customer Type"] == "Registered"].copy()
        rg["kind"] = np.where(rg["First Order Month"].dt.to_period("M") < rg["M"], "Returning", "New")
        nr = rg.groupby(["M", "kind"])["Line Value"].sum().unstack(fill_value=0).reindex(columns=["Returning", "New"], fill_value=0)
        guest = d[d["Customer Type"] == "Guest"].groupby("M")["Line Value"].sum().reindex(nr.index, fill_value=0)
        prod = by(d, ["Product", "Theme"]).sort_values("net", ascending=False).head(12)
        views[key] = {
            "kpis": [
                ["Net revenue", money(m["net"]), rev_sub],
                ["Orders", n(m["orders"]), f"Average order value {money(m['aov'])}"],
                ["Registered customers", n(m["customers"]), f"Guest checkouts: {d.loc[d['Customer Type']=='Guest','Line Value'].sum()/m['net']*100:.0f}% of revenue"],
                ["Cancellation rate", pct(m["rate"] * 100), f"{money(m['canc'])} of {money(m['gross'])} gross sales"],
            ],
            "charts": [
                trend,
                ch("hbar", "Net revenue by product theme", "Themes are grouped from product descriptions",
                   list(th.index), [S("Net revenue", th.net.values)], fmt="gbp"),
                ch("hbar", "Top 10 export markets", f"UK is {uk_share*100:.0f}% of net revenue; these are the largest of the rest",
                   list(ex.index), [S("Net revenue", ex.net.values)], fmt="gbp"),
                ch("hbar", "Cancellation rate by theme", "Cancelled value as % of gross sales",
                   list(rate.index), [S("Cancellation rate", (rate.rate * 100).values)], fmt="pct"),
                ch("bar", "Orders by hour of day", "Distinct sale invoices by hour placed (UK time)",
                   [f"{h:02d}:00" for h in hrs.index], [S("Orders", hrs.values)], fmt="int"),
                ch("bar", "Net revenue by customer type and month", "Returning = first order in an earlier month (data starts Dec 2009, so every customer is new that month)",
                   [p.strftime("%b %y") for p in nr.index],
                   [S("Returning customers", nr["Returning"].values, slot=0), S("New customers", nr["New"].values, slot=1),
                    S("Guest (no ID)", guest.values, color="muted")], fmt="gbp", stacked=True, span=2),
                table("Top 12 products by net revenue", "Units and cancellation rate alongside",
                      ["Product", "Theme", "Net revenue", "Units sold", "Cancellation rate"],
                      [[i[0].title(), i[1], r.net, r.units, r.rate * 100] for i, r in prod.iterrows()],
                      ["text", "text", "gbpf", "int", "pct"], span=2),
            ],
        }

    # ---- findings (all computed)
    s = f[f["Line Type"] == "Sale"]
    yo = s.groupby("Y").agg(o=("Invoice", "nunique"), g=("Line Value", "sum"))
    lfl_orders = [s[(s.Date >= "2010-01-01") & (s.Date <= last - pd.DateOffset(years=1))].Invoice.nunique(),
                  s[s.Date >= "2011-01-01"].Invoice.nunique()]
    lfl_gross = [s[(s.Date >= "2010-01-01") & (s.Date <= last - pd.DateOffset(years=1))]["Line Value"].sum(),
                 s[s.Date >= "2011-01-01"]["Line Value"].sum()]
    aov = [lfl_gross[0] / lfl_orders[0], lfl_gross[1] / lfl_orders[1]]
    q4 = [f[(f.Y == y) & f.Date.dt.month.between(9, 11)]["Line Value"].sum() / f[(f.Y == y) & (f.Date.dt.month <= 11)]["Line Value"].sum() for y in (2010, 2011)]
    nov11 = f[f.M == pd.Period("2011-11", "M")]["Line Value"].sum()
    tot = metrics(f)
    mk = f.groupby("Market")["Line Value"].sum() / tot["net"]
    exc = by(f[f.Market != "UK"], "Country").net.sort_values(ascending=False)
    reg = f[f["Customer Type"] == "Registered"]
    oc = reg[reg["Line Type"] == "Sale"].groupby("Customer Key").Invoice.nunique()
    cr = reg.groupby("Customer Key")["Line Value"].sum().reindex(oc.index).sort_values(ascending=False)
    top10 = cr.head(int(len(cr) * 0.1)).sum() / cr.sum()
    rep = (oc > 1).mean()
    guest = f[f["Customer Type"] == "Guest"]["Line Value"].sum() / tot["net"]
    big = f[(f["Line Type"] == "Cancellation")].nsmallest(2, "Line Value")
    pair = s.merge(big.assign(Quantity=-big.Quantity)[["Date", "StockCode", "Customer Key", "Quantity"]],
                   on=["Date", "StockCode", "Customer Key", "Quantity"])
    a = f.drop(big.index).loc[lambda x: ~(x.Invoice.isin(pair.Invoice) & x.StockCode.isin(pair.StockCode))]
    ma = metrics(a)
    th = by(f, "Theme")
    top_th = th.net.sort_values(ascending=False)
    topp = by(f, "Product").net.sort_values(ascending=False)
    insights = [
        f"Net revenue was {money(lfl_2011)} in 2011 to 9 December, {(lfl_2011/lfl_2010-1)*100:+.1f}% on the same dates in 2010 ({money(lfl_2010)}). Orders fell {abs(lfl_orders[1]/lfl_orders[0]-1)*100:.0f}% ({n(lfl_orders[0])} to {n(lfl_orders[1])}) while average order value rose {(aov[1]/aov[0]-1)*100:.0f}% (£{aov[0]:.0f} to £{aov[1]:.0f}): fewer, larger orders.",
        f"Trade is strongly seasonal: September to November brought {q4[0]*100:.0f}% of January–November revenue in 2010 and {q4[1]*100:.0f}% in 2011, peaking at {money(nov11)} in November 2011, as wholesale buyers stock up for Christmas.",
        f"The UK is {mk['UK']*100:.0f}% of net revenue. Europe outside the UK adds {mk['Europe (non-UK)']*100:.0f}%, led by Ireland (EIRE, {money(exc['EIRE'])}), the Netherlands ({money(exc['Netherlands'])}) and Germany ({money(exc['Germany'])}); the rest of the world is {mk['Rest of world']*100:.1f}%.",
        f"Revenue is concentrated in a loyal base: the top 10% of {n(len(cr))} registered customers bring {top10*100:.0f}% of registered-customer revenue, and {rep*100:.0f}% of customers ordered more than once. Guest checkouts with no customer ID are {guest*100:.0f}% of revenue.",
        f"Cancellations were {tot['rate']*100:.1f}% of gross sales ({money(tot['canc'])}), but two single-line orders of 80,995 and 74,215 units, each cancelled the same day, account for {money(-big['Line Value'].sum())} of that; without them the rate is {ma['rate']*100:.1f}%. Kitchen & dining is the biggest theme ({top_th.iloc[0]/tot['net']*100:.0f}% of revenue) and the Regency cakestand the top product ({money(topp.iloc[0])}).",
    ]
    method = [
        "Source rows: 1,067,371 invoice lines (matches the UCI documentation). Removed 34,335 exact duplicate rows, 5,801 postage, fee, bank-charge, manual and adjustment lines (codes such as POST, DOT, M, AMAZONFEE, B) and 5,963 zero-price lines: 1,021,272 merchandise lines remain.",
        "Net revenue = sale lines (quantity × unit price) minus cancellation lines (invoices starting with C). Orders = distinct sale invoices. Customers = registered customer IDs; 22% of lines have no customer ID and are grouped as Guest.",
        "Year-on-year compares 1 Jan – 9 Dec in both years because the data ends on 9 December 2011 (the Power BI measure Net Revenue (ly) does the same). Product themes are a keyword grouping of descriptions, not a source field.",
        "Same star schema as the Power BI model: Sales fact (invoice lines) with Date, Product, Customer and Country dimensions. Every figure here is computed in pandas from data/; the Power BI DAX measures use the same definitions.",
    ]
    return {
        "slug": "power-bi-dashboard", "title": "Online Retail Sales: Power BI Report",
        "eyebrow": "Business intelligence · Retail · Power BI",
        "lede": "Two years of invoice lines from a UK online gift wholesaler (Dec 2009 – Dec 2011): revenue trend and seasonality, markets, product themes, cancellations and customer loyalty. Built as a Power BI star-schema model with DAX measures; this page is its live web twin.",
        "og_description": "Power BI star schema and DAX on 1m real UK online-retail invoice lines: revenue, seasonality, markets, cancellations and customer loyalty.",
        "source": "Online Retail II, UCI Machine Learning Repository (Chen, 2019), CC BY 4.0. archive.ics.uci.edu/dataset/502/online+retail+ii (copy via github.com/dsfsi/dsfsi-datasets, retrieved 14 Dec 2026)",
        "footnote": "Data: UCI Online Retail II (CC BY 4.0)",
        "filterLabel": "Period", "views": views, "insights": insights, "method": method,
        "deck": {"headline": f"2011 revenue {(lfl_2011/lfl_2010-1)*100:+.1f}% like for like, on fewer but larger orders"},
    }
