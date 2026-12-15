"""Bereitet die DWD-Tageswerte fuer die Klima-Web-App auf.

Eingabe : dwd_klima_export/ (stationen.txt, taeglich/*.csv, deutschland/*.txt)
          + historische Karlsruher Klimareihe (Die_Klimareihe.csv)
Ausgabe : app/data/stationen.json, app/data/deutschland.json,
          app/data/s/<id>.json  (Jahres- und Monatswerte)
          app/data/d/<id>.json  (Tagesmittel, wird nur bei Bedarf geladen)

Regeln fuer Vollstaendigkeit:
  * Monatsmittel Temperatur: hoechstens 3 fehlende Tage
  * Jahresmittel / Schwellentage: alle 12 Monate gueltig
  * Niederschlag Monatssumme: hoechstens 1 fehlender Tag; Jahressumme: alle Monate gueltig
"""
import json, sys, re
from pathlib import Path
import numpy as np
import pandas as pd

SRC = Path(sys.argv[1])
KA_HIST = Path(sys.argv[2])
OUT = Path(sys.argv[3])
(OUT / "s").mkdir(parents=True, exist_ok=True)
(OUT / "d").mkdir(parents=True, exist_ok=True)

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]


def r1(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 1)


def lst(a, nd=1):
    return [None if pd.isna(v) else round(float(v), nd) for v in a]


def ilst(a):
    return [None if pd.isna(v) else int(v) for v in a]


def auswerten(df):
    """df: Spalten date (datetime), tm, tx, tn, rr -> dict mit Jahres-/Monatswerten."""
    df = df.dropna(subset=["tm", "tx", "tn", "rr"], how="all").copy()
    if df.empty:
        return None
    df["y"] = df.date.dt.year
    df["m"] = df.date.dt.month
    y0, y1 = int(df.y.min()), int(df.y.max())
    idx = pd.MultiIndex.from_product([range(y0, y1 + 1), range(1, 13)], names=["y", "m"])
    tage = pd.Series([pd.Period(f"{y}-{m:02d}").days_in_month for y, m in idx], index=idx)

    g = df.groupby(["y", "m"])
    cnt_tm = g.tm.count().reindex(idx, fill_value=0)
    cnt_tx = g.tx.count().reindex(idx, fill_value=0)
    cnt_tn = g.tn.count().reindex(idx, fill_value=0)
    cnt_rr = g.rr.count().reindex(idx, fill_value=0)
    m_tm = g.tm.mean().reindex(idx).where(cnt_tm >= tage - 3)
    m_rr = g.rr.sum(min_count=1).reindex(idx).where(cnt_rr >= tage - 1)
    ok_t = (cnt_tx >= tage - 3) & (cnt_tn >= tage - 3)

    def zaehle(maske, ok):
        c = df.assign(k=maske).groupby(["y", "m"]).k.sum().reindex(idx, fill_value=0)
        okm = ok.groupby(level=0).all()
        return c.groupby(level=0).sum().where(okm)

    jahre = list(range(y0, y1 + 1))
    tm_ok = m_tm.notna().groupby(level=0).all()
    y_tm = df.groupby("y").tm.mean().reindex(jahre).where(tm_ok)
    rr_ok = m_rr.notna().groupby(level=0).all()
    y_rr = m_rr.groupby(level=0).sum().where(rr_ok)
    ok_tx = (cnt_tx >= tage - 3)
    ok_tn = (cnt_tn >= tage - 3)
    hot = zaehle(df.tx >= 30, ok_tx)
    som = zaehle(df.tx >= 25, ok_tx)
    eis = zaehle(df.tx < 0, ok_tx)
    fro = zaehle(df.tn < 0, ok_tn)
    trop = zaehle(df.tn >= 20, ok_tn)
    # Rand-Jahre ohne gueltige Werte abschneiden
    gueltig = [j for j in jahre if not pd.isna(y_tm.get(j)) or not pd.isna(y_rr.get(j))
               or m_tm.loc[j].notna().any() or m_rr.loc[j].notna().any()]
    if not gueltig:
        return None
    a, b = min(gueltig), max(gueltig)
    sel = [j for j in jahre if a <= j <= b]
    msel = [(j, m) for j in sel for m in range(1, 13)]
    return {
        "y0": a,
        "jahr": {
            "tm": lst(y_tm.reindex(sel), 2), "rr": lst(y_rr.reindex(sel), 0),
            "heiss": ilst(hot.reindex(sel)), "sommer": ilst(som.reindex(sel)),
            "frost": ilst(fro.reindex(sel)), "eis": ilst(eis.reindex(sel)),
            "tropen": ilst(trop.reindex(sel)),
        },
        "monat": {"tm": lst(m_tm.reindex(msel), 2), "rr": lst(m_rr.reindex(msel), 1)},
    }, df


def tagesdatei(df, pfad):
    df = df.dropna(subset=["tm"])
    if df.empty:
        return False
    start = df.date.min()
    full = pd.date_range(start, df.date.max(), freq="D")
    s = df.set_index("date").tm.reindex(full)
    pfad.write_text(json.dumps({"start": start.strftime("%Y-%m-%d"), "tm": lst(s, 1)},
                               separators=(",", ":")))
    return True


def beispiel(df):
    """Die ersten 6 vollstaendigen Tage fuer die Rohdaten-Tabelle."""
    d = df.dropna(subset=["tm", "tx", "tn"]).head(6)
    return [[r.date.strftime("%d.%m.%Y"), r1(r.tm), r1(r.tx), r1(r.tn)] for r in d.itertuples()]


# ---------- Stationsliste ----------
zeilen = (SRC / "stationen.txt").read_text(encoding="latin-1").splitlines()[2:]
meta = {}
for z in zeilen:
    if not z.strip():
        continue
    mt = re.match(r"\s*(\d+)\s+\d+\s+\d+\s+(-?\d+)\s+([\d.]+)\s+([\d.]+) (.+?)\s{2,}(.+?)\s{2,}", z)
    if not mt:
        print("Unlesbar:", z[:80]); continue
    sid, h, lat, lon, name, land = mt.groups()
    meta[sid] = dict(id=sid, name=name.strip(), land=land.strip(), h=int(h), lat=float(lat), lon=float(lon))

stationen = []
for f in sorted((SRC / "taeglich").glob("*.csv")):
    sid = f.stem
    if sid not in meta:
        continue
    raw = pd.read_csv(f, dtype={"d": str})
    if raw.empty:
        continue
    raw["date"] = pd.to_datetime(raw.d, format="%Y%m%d")
    res = auswerten(raw[["date", "tm", "tx", "tn", "rr"]])
    if res is None:
        continue
    out, df = res
    nT = sum(v is not None for v in out["jahr"]["tm"])
    nR = sum(v is not None for v in out["jahr"]["rr"])
    if nT == 0 and nR == 0:
        continue
    hatTag = tagesdatei(df, OUT / "d" / f"{sid}.json")
    out.update(id=sid, beispiel=beispiel(df))
    (OUT / "s" / f"{sid}.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    jt = [out["y0"] + i for i, v in enumerate(out["jahr"]["tm"]) if v is not None]
    jr = [out["y0"] + i for i, v in enumerate(out["jahr"]["rr"]) if v is not None]
    m = meta[sid]
    stationen.append(dict(m, nT=nT, nR=nR, von=min(jt + jr), bis=max(jt + jr), tag=hatTag))

# ---------- Karlsruhe historisch (1779-2022) ----------
# Hinweis: Die Reihe wird NICHT mit Rheinstetten verlaengert, weil die Station
# am Stadtrand liegt und rund 0,5 Grad kuehler misst (sonst kuenstlicher Sprung).
if KA_HIST.exists():
    ka = pd.read_csv(KA_HIST)
    ka = ka.rename(columns={"Datum": "date", "Tmean": "tm", "Tmax": "tx", "Tmin": "tn"})
    ka["date"] = pd.to_datetime(ka.date)
    ka["rr"] = np.nan
    ka = ka[["date", "tm", "tx", "tn", "rr"]]
    out, df = auswerten(ka)
    out.update(id="KA", beispiel=beispiel(df))
    tagesdatei(df, OUT / "d" / "KA.json")
    (OUT / "s" / "KA.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    nT = sum(v is not None for v in out["jahr"]["tm"])
    jt = [out["y0"] + i for i, v in enumerate(out["jahr"]["tm"]) if v is not None]
    stationen.append(dict(id="KA", name="Karlsruher Klimareihe (seit 1779)", land="Baden-Württemberg",
                          h=112, lat=49.0094, lon=8.4044, nT=nT, nR=0, von=min(jt), bis=max(jt),
                          tag=True, historisch=True))


else:
    print("Hinweis: Karlsruher Klimareihe fehlt (", KA_HIST, ") – wird übersprungen")

(OUT / "stationen.json").write_text(json.dumps(stationen, separators=(",", ":"), ensure_ascii=False))

# ---------- Deutschland- und Bundeslaender-Mittel ----------
LAND_MAP = {"Baden-Wuerttemberg": "Baden-Württemberg", "Thueringen": "Thüringen"}


def lies_gebiet(pfad):
    txt = pfad.read_text(encoding="latin-1").splitlines()
    kopf = [k.strip() for k in txt[1].split(";")]
    rows = [z.split(";") for z in txt[2:] if z.strip()]
    df = pd.DataFrame([[c.strip() for c in r[:len(kopf)]] for r in rows], columns=kopf)
    df = df.loc[:, [k for k in df.columns if k]]
    return df


regionen = ["Deutschland", "Baden-Wuerttemberg", "Bayern", "Brandenburg/Berlin", "Hessen",
            "Mecklenburg-Vorpommern", "Niedersachsen/Hamburg/Bremen", "Nordrhein-Westfalen",
            "Rheinland-Pfalz", "Saarland", "Sachsen", "Sachsen-Anhalt", "Schleswig-Holstein",
            "Thueringen"]
de = {"regionen": [LAND_MAP.get(r, r) for r in regionen]}
for gr in ["tm", "rr"]:
    j = lies_gebiet(SRC / "deutschland" / f"regional_averages_{gr}_year.txt")
    jahre = j.iloc[:, 0].astype(int).tolist()
    de["y0"] = jahre[0]
    de[gr + "_jahr"] = {LAND_MAP.get(r, r): [float(v) for v in j[r]] for r in regionen}
    mon = {}
    for m in range(1, 13):
        t = lies_gebiet(SRC / "deutschland" / f"regional_averages_{gr}_{m:02d}.txt")
        mon[m] = t
    # Monatsreihe flach: Jahr*12+Monat ab y0
    flat = {}
    for r in regionen:
        werte = []
        for jahr in jahre:
            for m in range(1, 13):
                t = mon[m]
                z = t[t.iloc[:, 0].astype(int) == jahr]
                werte.append(float(z[r].iloc[0]) if len(z) else None)
        flat[LAND_MAP.get(r, r)] = werte
    de[gr + "_monat"] = flat
(OUT / "deutschland.json").write_text(json.dumps(de, separators=(",", ":"), ensure_ascii=False))
print(len(stationen), "Stationen geschrieben")
