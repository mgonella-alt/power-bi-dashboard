"""Write the Power BI Project (PBIP) for the Online Retail II report as code:
semantic model in TMDL and report in PBIR (JSON per page and visual).

Open powerbi/OnlineRetail.pbip in Power BI Desktop, set the DataFolder parameter to the
folder holding data/ (Transform data > Edit parameters), refresh, then File > Save as .pbix.

Run:  python analysis/make_pbip.py [data folder on the Windows machine]
"""
import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PB = ROOT / "powerbi"
NAME = "OnlineRetail"
DATA_FOLDER = sys.argv[1] if len(sys.argv) > 1 else r"C:\PowerBI\power-bi-dashboard\data" + "\\"
if not DATA_FOLDER.endswith("\\"):
    DATA_FOLDER += "\\"

T = "\t"


def w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def wj(path: Path, obj) -> None:
    w(path, json.dumps(obj, indent=2, ensure_ascii=False))


def gid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "power-bi-dashboard/" + seed))


# ---------------------------------------------------------------- semantic model (TMDL)
def m_block(lines):
    return "\n".join(T * 4 + ln for ln in lines)


def csv_source(file, types, gz=False, nulls=()):
    content = f'Binary.Decompress(File.Contents(DataFolder & "{file}"), Compression.GZip)' if gz \
        else f'File.Contents(DataFolder & "{file}")'
    type_list = ", ".join(f'{{"{c}", {t}}}' for c, t in types)
    lines = [
        "let",
        f"    Source = Csv.Document({content}, [Delimiter = \",\", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),",
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
    ]
    step = "Promoted"
    if nulls:
        cols = ", ".join(f'"{c}"' for c in nulls)
        lines.append(f'    Blanks = Table.ReplaceValue({step}, "", null, Replacer.ReplaceValue, {{{cols}}}),')
        step = "Blanks"
    lines.append(f'    Typed = Table.TransformColumnTypes({step}, {{{type_list}}}, "en-GB")')
    lines += ["in", "    Typed"]
    return m_block(lines)


M_TYPE = {"string": "type text", "int64": "Int64.Type", "decimal": "Currency.Type", "dateTime": "type date"}


def q(name):
    return f"'{name}'" if (" " in name or name in ("Date",) or not name.replace("_", "").isalnum()) else name


def column(name, dtype, fmt=None, hidden=False, key=False, sort_by=None, summarize="none", desc=None):
    out = []
    if desc:
        out.append(f"{T}/// {desc}")
    out.append(f"{T}column {q(name)}")
    out.append(f"{T*2}dataType: {dtype}")
    if fmt:
        out.append(f"{T*2}formatString: {fmt}")
    if key:
        out.append(f"{T*2}isKey")
    if hidden:
        out.append(f"{T*2}isHidden")
    out.append(f"{T*2}summarizeBy: {summarize}")
    out.append(f"{T*2}sourceColumn: {name}")
    if sort_by:
        out.append(f"{T*2}sortByColumn: {q(sort_by)}")
    return "\n".join(out) + "\n"


def measure(name, expr, fmt, folder, desc):
    lines = [f"{T}/// {desc}"]
    expr_lines = expr.strip("\n").split("\n")
    if len(expr_lines) == 1:
        lines.append(f"{T}measure {q(name)} = {expr_lines[0].strip()}")
    else:
        lines.append(f"{T}measure {q(name)} =")
        lines += [T * 3 + ln for ln in expr_lines]
    lines.append(f"{T*2}formatString: {fmt}")
    lines.append(f"{T*2}displayFolder: {folder}")
    return "\n".join(lines) + "\n"


def table(name, desc, cols, file, gz=False, nulls=(), measures=(), data_category=None):
    head = [f"/// {desc}", f"table {q(name)}"]
    if data_category:
        head.append(f"{T}dataCategory: {data_category}")
    body = "\n".join(head) + "\n\n"
    for m in measures:
        body += measure(*m) + "\n"
    for c in cols:
        body += column(**c) + "\n"
    types = [(c["name"], M_TYPE[c["dtype"]]) for c in cols]
    body += f"{T}partition {q(name)} = m\n{T*2}mode: import\n{T*2}source =\n" + csv_source(file, types, gz, nulls) + "\n"
    return body


GBP = r"\£#,0"
GBP2 = r"\£#,0.00"
PCT = "0.0%"
INT = "#,0"

MEASURES = [
    ("Gross Sales", "CALCULATE ( SUM ( Sales[Line Value] ), Sales[Line Type] = \"Sale\" )", GBP, "Revenue",
     "Value of sale lines (quantity x unit price) before cancellations. Merchandise only: postage, fees and adjustments are excluded."),
    ("Cancellations", "- CALCULATE ( SUM ( Sales[Line Value] ), Sales[Line Type] = \"Cancellation\" )", GBP, "Revenue",
     "Value of cancelled lines (invoices starting with C), shown as a positive number."),
    ("Net Revenue", "[Gross Sales] - [Cancellations]", GBP, "Revenue",
     "Gross sales minus cancellations. The headline revenue measure."),
    ("Cancellation Rate", "DIVIDE ( [Cancellations], [Gross Sales] )", PCT, "Revenue",
     "Cancellations as a share of gross sales."),
    ("Orders", "CALCULATE ( DISTINCTCOUNT ( Sales[Invoice] ), Sales[Line Type] = \"Sale\" )", INT, "Orders",
     "Number of distinct sale invoices."),
    ("Average Order Value", "DIVIDE ( [Gross Sales], [Orders] )", GBP2, "Orders",
     "Gross sales per sale invoice."),
    ("Units Sold", "CALCULATE ( SUM ( Sales[Quantity] ), Sales[Line Type] = \"Sale\" )", INT, "Orders",
     "Units on sale lines."),
    ("Customers",
     "CALCULATE (\n    DISTINCTCOUNT ( Sales[Customer Key] ),\n    Sales[Line Type] = \"Sale\",\n    Customer[Customer Type] = \"Registered\"\n)",
     INT, "Customers", "Registered customers with at least one sale in the period (guest checkouts have no customer ID and are not counted)."),
    ("Revenue per Customer",
     "DIVIDE ( CALCULATE ( [Net Revenue], Customer[Customer Type] = \"Registered\" ), [Customers] )",
     GBP, "Customers", "Net revenue from registered customers divided by the number of registered customers."),
    ("Guest Revenue Share",
     "DIVIDE ( CALCULATE ( [Net Revenue], Customer[Customer Type] = \"Guest\" ), [Net Revenue] )",
     PCT, "Customers", "Share of net revenue from lines with no customer ID."),
    ("New Customers",
     "VAR __Start = MIN ( 'Date'[Date] )\nVAR __End = MAX ( 'Date'[Date] )\nRETURN\n    CALCULATE (\n        COUNTROWS ( Customer ),\n        Customer[Customer Type] = \"Registered\",\n        Customer[First Order Month] >= __Start,\n        Customer[First Order Month] <= __End\n    )",
     INT, "Customers", "Registered customers whose first order falls in the period. December 2009 includes every customer already trading when the data starts."),
    ("Returning Customer Revenue",
     "VAR __MonthStart = DATE ( YEAR ( MIN ( 'Date'[Date] ) ), MONTH ( MIN ( 'Date'[Date] ) ), 1 )\nRETURN\n    CALCULATE (\n        [Net Revenue],\n        Customer[Customer Type] = \"Registered\",\n        Customer[First Order Month] < __MonthStart\n    )",
     GBP, "Customers", "Net revenue from registered customers whose first order was before the start of the period's first month."),
    ("New Customer Revenue",
     "CALCULATE ( [Net Revenue], Customer[Customer Type] = \"Registered\" ) - [Returning Customer Revenue]",
     GBP, "Customers", "Net revenue from registered customers in the month (or period) of their first order."),
    ("Net Revenue (ly)",
     "VAR __LastDate = CALCULATE ( MAX ( Sales[Date] ), REMOVEFILTERS () )\nRETURN\n    CALCULATE (\n        [Net Revenue],\n        SAMEPERIODLASTYEAR ( 'Date'[Date] ),\n        KEEPFILTERS ( 'Date'[Date] <= EDATE ( __LastDate, -12 ) )\n    )",
     GBP, "Time intelligence", "Net revenue for the same period a year earlier, cut at the same day of the year as the last date in the data, so the part-month December 2011 is compared like for like."),
    ("Net Revenue YoY %",
     "IF (\n    HASONEVALUE ( 'Date'[Year] ),\n    DIVIDE ( [Net Revenue] - [Net Revenue (ly)], [Net Revenue (ly)] )\n)",
     PCT, "Time intelligence",
     "Year-on-year change in net revenue, like for like. Blank when more than one year is in view (pick a year in the slicer)."),
    ("Net Revenue (ytd)", "TOTALYTD ( [Net Revenue], 'Date'[Date] )", GBP, "Time intelligence",
     "Running total of net revenue from 1 January of the year."),
    ("Net Revenue Running Total",
     "VAR __MaxDate = MAX ( 'Date'[Date] )\nRETURN\n    CALCULATE (\n        [Net Revenue],\n        FILTER ( ALLSELECTED ( 'Date'[Date] ), 'Date'[Date] <= __MaxDate )\n    )",
     GBP, "Time intelligence", "Cumulative net revenue across the selected dates."),
]

TABLES = [
    dict(name="Sales", desc="Invoice lines (merchandise only): one row per sale or cancellation line, Dec 2009 to Dec 2011.",
         file="sales_lines.csv.gz", gz=True, measures=MEASURES,
         cols=[dict(name="Invoice", dtype="string"),
               dict(name="Date", dtype="dateTime", fmt="dd/mm/yyyy", hidden=True),
               dict(name="Hour", dtype="int64", desc="Hour of the invoice (UK time)."),
               dict(name="StockCode", dtype="string", hidden=True),
               dict(name="Customer Key", dtype="int64", hidden=True),
               dict(name="Country", dtype="string", hidden=True),
               dict(name="Quantity", dtype="int64", fmt=INT),
               dict(name="Unit Price", dtype="decimal", fmt=GBP2),
               dict(name="Line Value", dtype="decimal", fmt=GBP2),
               dict(name="Line Type", dtype="string")]),
    dict(name="Product", desc="One row per stock code, with its most common description and a keyword-derived theme.",
         file="products.csv",
         cols=[dict(name="StockCode", dtype="string", key=True),
               dict(name="Product", dtype="string"),
               dict(name="Theme", dtype="string", desc="Analyst grouping from keywords in the description (not a source field).")]),
    dict(name="Customer", desc="One row per customer ID, plus one Guest row (key -1) for lines without a customer ID.",
         file="customers.csv", nulls=("First Order Month", "Cohort Year"),
         cols=[dict(name="Customer Key", dtype="int64", key=True, hidden=True),
               dict(name="Customer", dtype="string"),
               dict(name="Customer Type", dtype="string"),
               dict(name="Home Country", dtype="string"),
               dict(name="First Order Month", dtype="dateTime", fmt="mmm yyyy"),
               dict(name="Cohort Year", dtype="int64", fmt="0")]),
    dict(name="Country", desc="Country of the invoice, grouped into markets.", file="countries.csv",
         cols=[dict(name="Country", dtype="string", key=True),
               dict(name="Market", dtype="string")]),
    dict(name="Date", desc="Calendar, 1 Dec 2009 to 31 Dec 2011.", file="dates.csv", data_category="Time",
         cols=[dict(name="Date", dtype="dateTime", fmt="dd/mm/yyyy", key=True),
               dict(name="Year", dtype="int64", fmt="0"),
               dict(name="Quarter", dtype="string"),
               dict(name="Month No", dtype="int64", hidden=True),
               dict(name="Month", dtype="string", sort_by="Month No"),
               dict(name="Year Month", dtype="string"),
               dict(name="Weekday No", dtype="int64", hidden=True),
               dict(name="Weekday", dtype="string", sort_by="Weekday No")]),
]

RELS = [("Sales", "Date", "Date", "Date"), ("Sales", "StockCode", "Product", "StockCode"),
        ("Sales", "Customer Key", "Customer", "Customer Key"), ("Sales", "Country", "Country", "Country")]


def build_model():
    sm = PB / f"{NAME}.SemanticModel"
    wj(sm / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {"qnaEnabled": False}})
    d = sm / "definition"
    w(d / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    refs = "\n".join(f"ref table {q(t['name'])}" for t in TABLES)
    w(d / "model.tmdl", "model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
      "\tsourceQueryCulture: en-GB\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
      f"{refs}\n")
    w(d / "expressions.tmdl",
      "/// Folder holding the CSV files from data/ (must end with a backslash).\n"
      f'expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n')
    for t in TABLES:
        w(d / "tables" / f"{t['name']}.tmdl",
          table(t["name"], t["desc"], t["cols"], t["file"], t.get("gz", False), t.get("nulls", ()),
                t.get("measures", ()), t.get("data_category")))
    rel = ""
    for ft, fc, tt, tc in RELS:
        rel += f"relationship {gid(ft + fc)}\n\tfromColumn: {q(ft)}.{q(fc)}\n\ttoColumn: {q(tt)}.{q(tc)}\n\n"
    w(d / "relationships.tmdl", rel)


# ---------------------------------------------------------------- report (PBIR)
VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.1.0/schema.json"


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def col(table_, name, active=True):
    """Column projection. Table visuals must not carry the "active" flag (Desktop fails to render them)."""
    p = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": table_}}, "Property": name}},
         "queryRef": f"{table_}.{name}", "nativeQueryRef": name}
    if active:
        p["active"] = True
    return p


def mea(name, table_="Sales"):
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": table_}}, "Property": name}},
            "queryRef": f"{table_}.{name}", "nativeQueryRef": name}


def sort_by(proj, direction="Descending"):
    return {"sort": [{"field": proj["field"], "direction": direction}], "isDefaultSort": True}


def title_objs(text):
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{text}'")}}]}


class Page:
    def __init__(self, pid, display):
        self.pid, self.display, self.visuals, self.n = pid, display, [], 0

    def add(self, vtype, x, y, wdt, h, roles=None, title=None, sort=None, objects=None, vco=None):
        self.n += 1
        name = f"{self.pid}_v{self.n:02d}"
        visual = {"visualType": vtype, "drillFilterOtherVisuals": True}
        if roles:
            if vtype == "tableEx":
                roles = {r: [{k: v for k, v in p.items() if k != "active"} for p in ps] for r, ps in roles.items()}
            visual["query"] = {"queryState": {r: {"projections": ps} for r, ps in roles.items()}}
            if sort:
                visual["query"]["sortDefinition"] = sort
        if objects:
            visual["objects"] = objects
        cont = dict(vco or {})
        if title:
            cont.update(title_objs(title))
        if cont:
            visual["visualContainerObjects"] = cont
        self.visuals.append({"$schema": VC, "name": name,
                             "position": {"x": x, "y": y, "z": self.n * 1000, "height": h, "width": wdt,
                                          "tabOrder": self.n * 1000},
                             "visual": visual})
        return name

    def textbox(self, text, sub, x=20, y=8, wdt=860, h=60):
        self.n += 1
        paras = [{"textRuns": [{"value": text, "textStyle": {"fontWeight": "bold", "fontSize": "20pt"}}]},
                 {"textRuns": [{"value": sub, "textStyle": {"fontSize": "10pt", "color": "#5f6b7a"}}]}]
        self.visuals.append({"$schema": VC, "name": f"{self.pid}_v{self.n:02d}",
                             "position": {"x": x, "y": y, "z": self.n * 1000, "height": h, "width": wdt,
                                          "tabOrder": self.n * 1000},
                             "visual": {"visualType": "textbox",
                                        "objects": {"general": [{"properties": {"paragraphs": paras}}]}}})

    def slicer(self, table_, name, x, y, wdt=180, h=62):
        return self.add("slicer", x, y, wdt, h, roles={"Values": [col(table_, name)]},
                        objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}]})

    def cards(self, measures, x=20, y=78, wdt=1240, h=100):
        return self.add("cardVisual", x, y, wdt, h, roles={"Data": [mea(m) for m in measures]},
                        objects={"layout": [{"properties": {"columnCount": lit(f"{len(measures)}L"),
                                                            "style": lit("'Cards'")}}],
                                 "value": [{"properties": {"displayUnits": lit("1D")}, "selector": {"id": "default"}}]},
                        vco={"title": [{"properties": {"show": lit("false")}}]})

    def write(self, base):
        pdir = base / "pages" / self.pid
        wj(pdir / "page.json", {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.4.0/schema.json",
            "name": self.pid, "displayName": self.display, "displayOption": "FitToPage",
            "height": 720, "width": 1280})
        for v in self.visuals:
            wj(pdir / "visuals" / v["name"] / "visual.json", v)


SUB = "UK online gift wholesaler, Dec 2009 to 9 Dec 2011. Source: UCI Online Retail II (CC BY 4.0)."


def build_report():
    rp = PB / f"{NAME}.Report"
    wj(rp / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    d = rp / "definition"
    wj(d / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"})
    wj(d / "report.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.0.0/schema.json",
        "themeCollection": {"customTheme": {"name": "retail_theme.json",
                                            "reportVersionAtImport": {"visual": "1.8.100", "report": "2.0.100", "page": "1.3.100"},
                                            "type": "RegisteredResources"}},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                              "items": [{"name": "retail_theme.json", "path": "retail_theme.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultFilterActionIsDataFilter": True,
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "allowInlineExploration": True, "useEnhancedTooltips": True}})
    wj(rp / "StaticResources" / "RegisteredResources" / "retail_theme.json", {
        "name": "Retail portfolio",
        "dataColors": ["#2563EB", "#94A3B8", "#F59E0B", "#10B981", "#EF4444", "#8B5CF6", "#0EA5E9", "#EC4899"],
        "background": "#FFFFFF", "foreground": "#1F2937", "tableAccent": "#2563EB"})

    p1 = Page("overview", "Overview")
    p1.textbox("Online retail sales performance", SUB)
    p1.slicer("Date", "Year", 900, 8)
    p1.slicer("Country", "Market", 1090, 8)
    p1.cards(["Net Revenue", "Net Revenue YoY %", "Orders", "Average Order Value", "Customers"])
    ym = col("Date", "Year Month")
    p1.add("lineChart", 20, 192, 820, 260, roles={"Category": [ym], "Y": [mea("Net Revenue"), mea("Net Revenue (ly)")]},
           title="Net revenue by month vs same month last year", sort=sort_by(ym, "Ascending"))
    nr = mea("Net Revenue")
    p1.add("clusteredBarChart", 860, 192, 400, 260, roles={"Category": [col("Product", "Theme")], "Y": [nr]},
           title="Net revenue by product theme", sort=sort_by(nr))
    p1.add("tableEx", 20, 466, 620, 240,
           roles={"Values": [col("Country", "Country"), col("Country", "Market"), mea("Net Revenue"), mea("Orders"),
                             mea("Average Order Value"), mea("Cancellation Rate")]},
           title="Countries", sort=sort_by(mea("Net Revenue")))
    p1.add("areaChart", 660, 466, 600, 240, roles={"Category": [ym], "Y": [mea("Net Revenue (ytd)")]},
           title="Year-to-date net revenue (running total, resets each January)", sort=sort_by(ym, "Ascending"))

    p2 = Page("products", "Products and cancellations")
    p2.textbox("Products and cancellations", SUB)
    p2.slicer("Date", "Year", 900, 8)
    p2.slicer("Product", "Theme", 1090, 8)
    p2.add("tableEx", 20, 78, 760, 628,
           roles={"Values": [col("Product", "Product"), col("Product", "Theme"), mea("Net Revenue"), mea("Units Sold"),
                             mea("Cancellation Rate")]},
           title="Products ranked by net revenue", sort=sort_by(mea("Net Revenue")))
    cr = mea("Cancellation Rate")
    p2.add("clusteredBarChart", 800, 78, 460, 300, roles={"Category": [col("Product", "Theme")], "Y": [cr]},
           title="Cancellation rate by theme", sort=sort_by(cr))
    hr = col("Sales", "Hour")
    p2.add("clusteredColumnChart", 800, 392, 460, 150, roles={"Category": [hr], "Y": [mea("Orders")]},
           title="Orders by hour of day", sort=sort_by(hr, "Ascending"))
    wd = col("Date", "Weekday")
    p2.add("clusteredColumnChart", 800, 556, 460, 150, roles={"Category": [wd], "Y": [mea("Orders")]},
           title="Orders by weekday", sort=sort_by(wd, "Ascending"))

    p3 = Page("customers", "Customers")
    p3.textbox("Customers: new and returning", SUB)
    p3.slicer("Date", "Year", 900, 8)
    p3.slicer("Country", "Market", 1090, 8)
    p3.cards(["Customers", "New Customers", "Revenue per Customer", "Guest Revenue Share"])
    p3.add("columnChart", 20, 192, 820, 300,
           roles={"Category": [ym], "Y": [mea("Returning Customer Revenue"), mea("New Customer Revenue")]},
           title="Net revenue from returning and new customers by month", sort=sort_by(ym, "Ascending"))
    cu = mea("Customers")
    p3.add("clusteredBarChart", 860, 192, 400, 300, roles={"Category": [col("Country", "Market")], "Y": [cu]},
           title="Customers by market", sort=sort_by(cu))
    cy = col("Customer", "Cohort Year")
    p3.add("tableEx", 20, 506, 620, 200,
           roles={"Values": [cy, mea("Customers"), mea("Net Revenue"), mea("Revenue per Customer")]},
           title="Customers by first-order year (cohort)", sort=sort_by(cy, "Ascending"))
    p3.add("lineChart", 660, 506, 600, 200, roles={"Category": [ym], "Y": [cu]},
           title="Active customers by month", sort=sort_by(ym, "Ascending"))

    pages = [p1, p2, p3]
    for p in pages:
        p.write(d)
    wj(d / "pages" / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p.pid for p in pages], "activePageName": pages[0].pid})


def build_pbip():
    wj(PB / f"{NAME}.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}})
    w(PB / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")


if __name__ == "__main__":
    build_model()
    build_report()
    build_pbip()
    print("PBIP written to", PB)
