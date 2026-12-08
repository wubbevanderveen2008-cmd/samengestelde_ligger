"""Vergelijk de JavaScript-rekenkern (engine.js) met de Python-rekenkern."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import excel_invoer
import toetsing

V = {"cc": "CC2", "categorie": "B - Kantoren", "systeem": "Ligger op 2 steunpunten", "L": 6000,
     "kip": "Nee", "momentlijn": "Gelijkmatig verdeeld", "aangrijping": "Bovenzijde", "kipkromme": "Auto",
     "eigengewicht": "Ja", "qG": 5, "qQ": 10, "gM0": 1, "gM1": 1, "gM2": 1.25, "f_tot": 0.004,
     "f_bij": 0.003, "zeeg": 0}
P = lambda **k: dict({"actief": "Ja", "staal": "S355", "plaatsing": "Stapel", "las_a": 5, "las_n": 2}, **k)
CASES = [
    (V, [], [P(type="SHS_warm", profiel="SHS 200x10", orientatie="Staand"), P(type="Plaat", b=300, t=15)]),
    (dict(V, L=8000), [{"x": 4000, "G": 10, "Q": 20}],
     [P(type="HEA", profiel="HEA 300", orientatie="Staand"), P(type="Plaat", b=350, t=20)]),
    (dict(V, systeem="Uitkraging (inklemming links)", L=3000), [],
     [P(type="Plaat", b=300, t=15), P(type="HEB", profiel="HEB 240", orientatie="Staand")]),
    (dict(V, systeem="Doorgaande ligger 2 gelijke velden"), [{"x": 3000, "G": 20, "Q": 30}],
     [P(type="UNP", profiel="UNP 200", orientatie="Open links"),
      P(type="UNP", profiel="UNP 200", orientatie="Open rechts", plaatsing="Rechts tegen", ref=1),
      P(type="Plaat", b=250, t=12, plaatsing="Onder", ref=1, dy=37.5)]),
    (dict(V, systeem="Ingeklemd - ingeklemd", kip="Ja"), [],
     [P(type="Plaat", b=300, t=15),
      P(type="Plaat", b=400, t=10, orientatie="Verticaal", plaatsing="Handmatig", dy=-110, dz=-215),
      P(type="Plaat", b=400, t=10, orientatie="Verticaal", plaatsing="Handmatig", dy=110, dz=-215),
      P(type="Plaat", b=300, t=15, plaatsing="Handmatig", dy=0, dz=-422.5)]),
    (V, [], [P(type="CHS", profiel="CHS 219.1x8"), P(type="Eigen_I", h=300, b=150, t=6, tf=10, plaatsing="Stapel"),
             P(type="RHS_koud", profiel="RHS 200x100x8", orientatie="Liggend")]),
]

py = []
for v, pl, ond in CASES:
    R = toetsing.bereken(excel_invoer.maak_inv(v, pl, ond))
    py.append({"uc": [round(t["uc"], 4) for t in R["toetsen"]], "Iy": R["eig"]["Iy"], "Mpl": R["eig"]["Mpl"],
               "kl": [R["klasse_pos"], R["klasse_neg"]], "voldoet": R["voldoet"]})

js_code = """
const L = require(%r);
const cases = %s;
const out = cases.map(([v,pl,ond]) => { const R = L.bereken(L.maakInv(v,pl,ond));
  return {uc:R.toetsen.map(t=>Math.round(t.uc*1e4)/1e4), Iy:R.eig.Iy, Mpl:R.eig.Mpl, kl:[R.klasse_pos,R.klasse_neg], voldoet:R.voldoet}; });
console.log(JSON.stringify(out));
""" % (os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine.js"), json.dumps(CASES))
js = json.loads(subprocess.run(["node", "-e", js_code], capture_output=True, text=True, check=True).stdout)

fout = 0
for i, (a, b) in enumerate(zip(py, js)):
    d_uc = max((abs(x - y) for x, y in zip(a["uc"], b["uc"])), default=0)
    ok = (len(a["uc"]) == len(b["uc"]) and d_uc < 2e-3 and abs(a["Iy"] / b["Iy"] - 1) < 1e-6
          and abs(a["Mpl"] / b["Mpl"] - 1) < 1e-6 and a["kl"] == b["kl"] and a["voldoet"] == b["voldoet"])
    fout += not ok
    print("case %d: %s  toetsen %d/%d  max verschil UC %.5f  klasse %s/%s" % (
        i + 1, "GELIJK" if ok else "VERSCHIL", len(a["uc"]), len(b["uc"]), d_uc, a["kl"], b["kl"]))
print("ALLES GELIJK" if not fout else "%d VERSCHILLEN" % fout)
