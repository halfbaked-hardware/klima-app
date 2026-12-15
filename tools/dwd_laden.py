"""Laedt die DWD-Klimadaten (Tageswerte aller Stationen + Gebietsmittel).

Wird automatisch von GitHub Actions ausgefuehrt (.github/workflows/app-bauen.yml).
Ergebnis: ein Ordner im selben Aufbau wie frueher das R-Skript ihn erzeugt hat:
  <ziel>/stationen.txt, <ziel>/taeglich/<id>.csv, <ziel>/deutschland/*.txt

Aufruf:  python tools/dwd_laden.py <zielordner> [basis-url]
"""
import csv, io, os, re, sys, time, zipfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ZIEL = Path(sys.argv[1])
BASIS = sys.argv[2] if len(sys.argv) > 2 else "https://opendata.dwd.de/climate_environment/CDC"
KL = f"{BASIS}/observations_germany/climate/daily/kl"


def hole(url, versuche=4):
    for i in range(versuche):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == versuche - 1:
                print("Fehler:", url, e)
                return None
            time.sleep(2 * (i + 1))


def zips(ordner):
    html = (hole(f"{KL}/{ordner}/") or b"").decode("latin-1")
    return sorted(set(re.findall(r'tageswerte_KL_\d{5}_[^"\']*?\.zip', html)))


def lies_produkt(daten):
    with zipfile.ZipFile(io.BytesIO(daten)) as z:
        namen = [n for n in z.namelist() if n.startswith("produkt_klima_tag")]
        if not namen:
            return []
        text = z.read(namen[0]).decode("latin-1")
    zeilen = [z.split(";") for z in text.splitlines() if z.strip()]
    kopf = [k.strip().upper() for k in zeilen[0]]
    idx = {k: kopf.index(k) for k in ["MESS_DATUM", "TMK", "TXK", "TNK", "RSK"] if k in kopf}
    out = []
    for z in zeilen[1:]:
        def w(k):
            if k not in idx:
                return ""
            v = z[idx[k]].strip()
            return "" if v in ("-999", "-999.0") else v
        out.append((z[idx["MESS_DATUM"]].strip(), w("TMK"), w("TXK"), w("TNK"), w("RSK")))
    return out


def station(sid, dateien):
    reihen = {}
    # historische (gepruefte) Werte zuletzt eintragen, damit sie Vorrang haben
    for ordner, name in sorted(dateien, key=lambda t: t[0] != "recent"):
        daten = hole(f"{KL}/{ordner}/{name}")
        if daten:
            for zeile in lies_produkt(daten):
                reihen[zeile[0]] = zeile
    if not reihen:
        return sid, False
    with open(ZIEL / "taeglich" / f"{sid}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["d", "tm", "tx", "tn", "rr"])
        for d in sorted(reihen):
            w.writerow(reihen[d])
    return sid, True


def main():
    (ZIEL / "taeglich").mkdir(parents=True, exist_ok=True)
    (ZIEL / "deutschland").mkdir(exist_ok=True)
    print("Stationsliste ...")
    (ZIEL / "stationen.txt").write_bytes(hole(f"{KL}/historical/KL_Tageswerte_Beschreibung_Stationen.txt"))
    print("Deutschland-Mittel ...")
    gm = ["annual/air_temperature_mean/regional_averages_tm_year.txt",
          "annual/precipitation/regional_averages_rr_year.txt"]
    gm += [f"monthly/air_temperature_mean/regional_averages_tm_{m:02d}.txt" for m in range(1, 13)]
    gm += [f"monthly/precipitation/regional_averages_rr_{m:02d}.txt" for m in range(1, 13)]
    for f in gm:
        d = hole(f"{BASIS}/regional_averages_DE/{f}")
        if d is None:
            sys.exit(f"Gebietsmittel fehlt: {f}")
        (ZIEL / "deutschland" / Path(f).name).write_bytes(d)
    print("Dateilisten ...")
    alle = {}
    for ordner in ("historical", "recent"):
        for n in zips(ordner):
            alle.setdefault(n.split("_")[2], []).append((ordner, n))
    print(len(alle), "Stationen")
    if len(alle) < int(os.environ.get('MIN_STATIONEN', 100)):
        sys.exit("Zu wenige Stationen gefunden – DWD-Server nicht erreichbar?")
    fertig = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for sid, ok in ex.map(lambda kv: station(*kv), alle.items()):
            fertig += ok
    print(fertig, "Stationen gespeichert")


if __name__ == "__main__":
    main()
