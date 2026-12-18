#!/usr/bin/env python3
"""Erzeugt die englische Fassung docs/en.html aus docs/index.html.

Alle Texte der App stehen auf Deutsch in docs/index.html. Die englischen
Übersetzungen stehen in tools/uebersetzung_en.json (deutscher Text -> englischer Text).

Aufruf:
  python3 tools/uebersetzen.py           # baut docs/en.html und listet fehlende Übersetzungen
  python3 tools/uebersetzen.py --fehlend # schreibt fehlende Texte nach tools/fehlend_en.json

Wird ein deutscher Text in index.html geändert, fehlt danach seine Übersetzung:
Die Stelle bleibt in en.html deutsch, und das Skript nennt sie. Dann in
uebersetzung_en.json den neuen deutschen Text mit seiner Übersetzung eintragen.
"""
import json, re, sys, pathlib

WURZEL = pathlib.Path(__file__).resolve().parent.parent
QUELLE = WURZEL / 'docs' / 'index.html'
ZIEL = WURZEL / 'docs' / 'en.html'
TABELLE = WURZEL / 'tools' / 'uebersetzung_en.json'

INLINE = r'(?:b|i|em|strong|sub|sup|br|a|abbr|small|code)'
HAT_TEXT = re.compile(r'[A-Za-zÄÖÜäöüß]{2}')


def ist_text(t, vorlage=False):
    """Grobe Auswahl: Was sieht nach sichtbarem Text aus (und nicht nach Code)?"""
    kern = re.sub(r'<[^>]*>', '', t).strip()
    if not HAT_TEXT.search(kern):
        return False
    if vorlage:  # Textteile in `...${}...` sind fast immer sichtbarer Text
        return True
    if re.fullmatch(r'[a-z][A-Za-z0-9_\-]*', kern):  # Schlüssel, Ids, Klassen
        return False
    if re.match(r'^[#.\[]|^\w+\(|^rgba?\(|^var\(|^https?:|^data/|^lib/', kern):
        return False
    return True


def kern_bereich(src, a, b):
    """Führende und folgende Leerzeichen abschneiden."""
    while a < b and src[a].isspace():
        a += 1
    while b > a and src[b - 1].isspace():
        b -= 1
    return a, b


def html_segmente(src, a0, b0, out):
    teil = src[a0:b0]
    # Attribute mit sichtbarem Text
    for m in re.finditer(r'\b(?:aria-label|title|placeholder|alt)="([^"]*)"', teil):
        s, e = a0 + m.start(1), a0 + m.end(1)
        out.append((s, e))
    # Textläufe zwischen Block-Tags (Inline-Tags gehören dazu)
    lauf = re.compile(r'(?:[^<]|<\/?' + INLINE + r'\b[^>]*>)+')
    pos = 0
    while pos < len(teil):
        if teil[pos] == '<' and not re.match(r'<\/?' + INLINE + r'\b', teil[pos:]):
            ende = teil.find('>', pos)
            pos = len(teil) if ende < 0 else ende + 1
            continue
        m = lauf.match(teil, pos)
        if not m:
            pos += 1
            continue
        s, e = kern_bereich(src, a0 + m.start(), a0 + m.end())
        if e > s:
            out.append((s, e))
        pos = m.end()


def js_segmente(src, a, b, out):
    i = a

    def vorlage(i):
        # i zeigt auf das Zeichen nach `
        start = i
        while i < b:
            c = src[i]
            if c == '\\':
                i += 2
                continue
            if c == '`':
                s, e = kern_bereich(src, start, i)
                if e > s:
                    out.append((s, e, True))
                return i + 1
            if c == '$' and src[i + 1] == '{':
                s, e = kern_bereich(src, start, i)
                if e > s:
                    out.append((s, e, True))
                i = ausdruck(i + 2)
                start = i
                continue
            i += 1
        return i

    def ausdruck(i):
        tiefe = 1
        while i < b:
            c = src[i]
            if c in '\'"':
                i = zeichenkette(i + 1, c)
                continue
            if c == '`':
                i = vorlage(i + 1)
                continue
            if c == '{':
                tiefe += 1
            elif c == '}':
                tiefe -= 1
                if tiefe == 0:
                    return i + 1
            i += 1
        return i

    def zeichenkette(i, q):
        start = i
        while i < b:
            c = src[i]
            if c == '\\':
                i += 2
                continue
            if c == q:
                if i > start:
                    out.append((start, i))
                return i + 1
            if c == '\n':
                return i + 1
            i += 1
        return i

    while i < b:
        c = src[i]
        if src.startswith('//', i):
            i = src.find('\n', i)
            i = b if i < 0 else i
            continue
        if src.startswith('/*', i):
            i = src.find('*/', i) + 2
            continue
        if c in '\'"':
            i = zeichenkette(i + 1, c)
            continue
        if c == '`':
            i = vorlage(i + 1)
            continue
        i += 1


def segmente(src):
    out = []
    pos = 0
    for m in re.finditer(r'<(script|style)\b([^>]*)>(.*?)</\1>', src, re.S):
        html_segmente(src, pos, m.start(), out)
        if m.group(1) == 'script' and 'src=' not in m.group(2):
            js_segmente(src, m.start(3), m.end(3), out)
        pos = m.end()
    html_segmente(src, pos, len(src), out)
    seg = {}
    for x in out:
        seg[(x[0], x[1])] = seg.get((x[0], x[1]), False) or (len(x) > 2 and x[2])
    return [(s, e) for (s, e), v in sorted(seg.items()) if ist_text(src[s:e], v)]


# Code-Anpassungen für die englische Fassung (keine Texte, sondern Formate und Verweise)
ANPASSUNGEN = [
    ('<html lang="de">', '<html lang="en">'),
    ("toLocaleString('de-DE'", "toLocaleString('en-GB'"),
    ("separators: ',.'", "separators: '.,'"),
    ('href="en.html" data-sprache="en"', 'href="index.html" data-sprache="de"'),
    ('>EN</a>', '>DE</a>'),
]


def bauen(nur_fehlend=False):
    src = QUELLE.read_text(encoding='utf-8')
    tab = json.loads(TABELLE.read_text(encoding='utf-8')) if TABELLE.exists() else {}
    fehlend, teile, pos = [], [], 0
    for s, e in segmente(src):
        if s < pos:  # liegt in einem schon übersetzten Abschnitt
            continue
        t = src[s:e]
        teile.append(src[pos:s])
        if t in tab and tab[t] is not None:
            teile.append(tab[t])
        else:
            teile.append(t)
            if t not in fehlend:
                fehlend.append(t)
        pos = e
    teile.append(src[pos:])
    en = ''.join(teile)
    for a, b in ANPASSUNGEN:
        en = en.replace(a, b)
    # Einträge mit null sind bewusst unübersetzt (z. B. Eigennamen)
    fehlend = [t for t in fehlend if t not in tab]
    if nur_fehlend:
        (WURZEL / 'tools' / 'fehlend_en.json').write_text(json.dumps({t: '' for t in fehlend}, ensure_ascii=False, indent=1), encoding='utf-8')
        print(len(fehlend), 'fehlende Texte nach tools/fehlend_en.json geschrieben')
        return
    ZIEL.write_text(en, encoding='utf-8')
    print('docs/en.html geschrieben.')
    if fehlend:
        print(f'{len(fehlend)} Text(e) ohne Übersetzung (bleiben deutsch):')
        for t in fehlend:
            print('  -', t[:110].replace('\n', ' '))


if __name__ == '__main__':
    bauen('--fehlend' in sys.argv)
