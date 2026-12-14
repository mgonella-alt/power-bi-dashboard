import numpy as np, pandas as pd

def ch(type, title, sub="", labels=None, series=None, **kw):
    d = {"type": type, "title": title, "sub": sub}
    if labels is not None:
        d["labels"] = [str(x) for x in labels]
    if series is not None:
        d["series"] = series
    d.update(kw)
    return d

def S(name, data, **kw):
    d = {"name": name, "data": [None if (v is None or (isinstance(v, float) and np.isnan(v))) else float(v) for v in data]}
    d.update(kw)
    return d

def hbar_from(sr, title, sub="", name="Value", fmt="num", top=None, **kw):
    sr = sr.sort_values(ascending=False)
    if top:
        sr = sr.head(top)
    return ch("hbar", title, sub, list(sr.index), [S(name, sr.values)], fmt=fmt, **kw)

def money(v, sym="£"):
    a = abs(v)
    if a >= 1e9: return f"{sym}{v/1e9:.2f}bn"
    if a >= 1e6: return f"{sym}{v/1e6:.2f}m"
    if a >= 1e3: return f"{sym}{v/1e3:.1f}k"
    return f"{sym}{v:,.0f}"

def n(v):
    return f"{v:,.0f}"

def pct(v, d=1):
    return f"{v:.{d}f}%"

def table(title, sub, columns, rows, colfmt=None, **kw):
    return {"type": "table", "title": title, "sub": sub, "columns": columns,
            "rows": [[(None if (isinstance(x, float) and np.isnan(x)) else (x.item() if hasattr(x, "item") else x)) for x in r] for r in rows],
            "colfmt": colfmt, **kw}

def fold(sr, k=7, other="Other"):
    """Keep top-k categories, fold the rest into Other."""
    sr = sr.sort_values(ascending=False)
    if len(sr) <= k + 1:
        return sr
    head = sr.head(k)
    head[other] = sr.iloc[k:].sum()
    return head
