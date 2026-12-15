"""Fasst die Einzeldateien zu Paketen zusammen (weniger Dateien fuer das Hosting)."""
import json, sys
from pathlib import Path
D = Path(sys.argv[1])
st = json.load(open(D / "stationen.json"))
GS, GD = 40, 10
for i, s in enumerate(st):
    s["cs"], s["cd"] = i // GS, i // GD
def pack(sub, key, n):
    gruppen = {}
    for s in st:
        f = D / sub / f"{s['id']}.json"
        if f.exists():
            gruppen.setdefault(s[key], {})[s["id"]] = json.loads(f.read_text())
            f.unlink()
    for g, inhalt in gruppen.items():
        (D / sub / f"p{g:03d}.json").write_text(json.dumps(inhalt, separators=(",", ":"), ensure_ascii=False))
pack("s", "cs", GS); pack("d", "cd", GD)
(D / "stationen.json").write_text(json.dumps(st, separators=(",", ":"), ensure_ascii=False))
print("ok", len(list((D/"s").glob("*.json"))), len(list((D/"d").glob("*.json"))))
