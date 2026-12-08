"""Controle van de rekenkern tegen tabelwaarden (tabellenboek) en handformules."""
import doorsnede as ds
import ligger as lg

REF = [  # type, profiel, A cm2, Iy cm4, Wpl cm3, Iz cm4   (tabelwaarden)
    ("HEA", "HEA 200", 53.8, 3692, 429.5, 1336),
    ("IPE", "IPE 300", 53.8, 8356, 628.4, 604),
    ("HEB", "HEB 300", 149.1, 25170, 1869, 8563),
    ("SHS_warm", "SHS 200x10", 74.9, 4470, 531, 4470),
    ("CHS", "CHS 219.1x8", 53.1, 2960, 359, 2960),
]
for t, p, A, Iy, Wpl, Iz in REF:
    delen, _ = ds.bouw_doorsnede([{"type": t, "profiel": p, "staal": "S235"}])
    e = ds.eigenschappen(delen)
    print("%-12s A %6.1f (%6.1f)  Iy %7.0f (%7.0f)  Wpl %6.1f (%6.1f)  Iz %6.0f (%6.0f)" % (
        p, e["A"] / 100, A, e["Iy"] / 1e4, Iy, e["Wpl"] / 1e3, Wpl, e["Iz"] / 1e4, Iz))

# ligger: q = 10 N/mm, L = 6000, EI
EI = 210000 * 1e8
r = lg.los_op(6000, lg.steunpunten("Ligger op 2 steunpunten", 6000)[1], EI, 10, [])
print("M max %.2f kNm (verwacht %.2f)" % (r["M"].max() / 1e6, 10 * 6000 ** 2 / 8 / 1e6))
print("w max %.2f mm (verwacht %.2f)" % (r["w"].max(), 5 * 10 * 6000 ** 4 / 384 / EI))
r = lg.los_op(6000, lg.steunpunten("Ingeklemd - ingeklemd", 6000)[1], EI, 10, [])
print("M steun %.2f kNm (verwacht %.2f)" % (r["M"].min() / 1e6, -10 * 6000 ** 2 / 12 / 1e6))
r = lg.los_op(3000, lg.steunpunten("Uitkraging (inklemming links)", 3000)[1], EI, 0, [(3000, 10000)])
print("Uitkraging M %.2f kNm (verwacht -30), w %.2f (verwacht %.2f)" % (
    r["M"].min() / 1e6, r["w"].max(), 10000 * 3000 ** 3 / 3 / EI))

# samengesteld: koker + plaat
delen, m = ds.bouw_doorsnede([
    {"type": "SHS_warm", "profiel": "SHS 200x10", "plaatsing": "Stapel", "staal": "S355"},
    {"type": "Plaat", "b": 300, "t": 15, "orientatie": "Horizontaal", "plaatsing": "Stapel",
     "staal": "S355"}])
e = ds.eigenschappen(delen)
print(m)
print({k: round(v, 1) for k, v in e.items() if isinstance(v, float)})
print(ds.classificeer(delen, e, 1)[0], ds.classificeer(delen, e, -1))
