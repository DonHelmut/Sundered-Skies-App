"""Wertet data/nutzung.json aus: was wurde nie angefasst?

Aufruf: python werkzeuge/nutzung.py [data-Ordner]
Listet (1) alle Spielaktionen, die der Server kennt, mit Zähler - ganz oben
die nie benutzten - und (2) die gezählten Klick-Ziele der Oberfläche.
"""
import json
import re
import sys
from pathlib import Path

wurzel = Path(__file__).resolve().parent.parent
daten = Path(sys.argv[1]) if len(sys.argv) > 1 else wurzel / "data"
try:
    z = json.loads((daten / "nutzung.json").read_text(encoding="utf-8"))
except FileNotFoundError:
    sys.exit("Noch keine Zählung (data/nutzung.json fehlt) - erst einen Abend spielen.")

quelle = (wurzel / "server" / "game.py").read_text(encoding="utf-8")
bekannt = sorted(set(re.findall(r"def _do_(\w+)", quelle)) | set(re.findall(r'\bt == "(\w+)"', quelle)))
tage = sorted({t for e in z.values() for t in e.get("tage", {})})
print(f"Gezählte Tage: {', '.join(tage) or '-'}\n")

nie = [a for a in bekannt if f"aktion:{a}" not in z]
print(f"== Aktionen NIE benutzt ({len(nie)} von {len(bekannt)}) ==")
print("\n".join(f"  {a}" for a in nie))
print("\n== Aktionen benutzt (selten zuerst) ==")
for k, e in sorted(((k, e) for k, e in z.items() if k.startswith("aktion:")), key=lambda x: x[1]["n"]):
    print(f"  {e['n']:>5}x  {k[7:]}  {e.get('rollen', {})}")
print("\n== Klick-Ziele (selten zuerst) ==")
for k, e in sorted(((k, e) for k, e in z.items() if k.startswith("klick:")), key=lambda x: x[1]["n"]):
    print(f"  {e['n']:>5}x  {k[6:]}")
