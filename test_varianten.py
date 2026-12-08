"""Rooktest van verschillende doorsnede-opbouwen en systemen."""
import copy
import excel_invoer
import excel_rapport
import toetsing

basis = excel_invoer.lees_invoer("Invoer_samengestelde_ligger.xlsx")


def run(naam, onderdelen, **kw):
    inv = copy.deepcopy(basis)
    inv.update(kw)
    for i, o in enumerate(onderdelen, start=1):
        o.setdefault("nr", i)
        o.setdefault("staal", "S355")
        o.setdefault("orientatie", "Horizontaal" if o["type"] == "Plaat" else "Staand")
        o.setdefault("plaatsing", "Stapel")
        o.setdefault("las_a", 4)
        o.setdefault("las_n", 2)
    inv["onderdelen"] = onderdelen
    R = toetsing.bereken(inv)
    e = R["eig"]
    print("\n== %s: A=%.0f Iy=%.0f cm4 Wpl=%.0f cm3 kl+%d kl-%d It=%.0f Iw=%.3g zs=%.1f" % (
        naam, e["A"], e["Iy"] / 1e4, e["Wpl"] / 1e3, R["klasse_pos"], R["klasse_neg"],
        e["It"] / 1e4, e["Iw"], e["zs"]))
    for t in R["toetsen"]:
        print("   %-50s %7.3f %s | %s" % (t["naam"], t["uc"], "OK " if t["ok"] else "NOK", t["opm"][:70]))
    for m in R["meldingen"]:
        print("   ! " + m)
    return R


run("HEA300 + plaat 350x20 onder", [
    {"type": "HEA", "profiel": "HEA 300"},
    {"type": "Plaat", "b": 350, "t": 20}], L=8000)
# Controle kip: kale IPE300 vs hand (Mcr IPE300, L=6m, C1=1.127, belasting boven)
run("IPE 300 los", [{"type": "IPE", "profiel": "IPE 300", "staal": "S235"}],
    L=6000, aangrijping="Dwarskrachtcentrum")
run("Uitkraging HEB240 + plaat boven", [
    {"type": "Plaat", "b": 300, "t": 15},
    {"type": "HEB", "profiel": "HEB 240"}], systeem="Uitkraging (inklemming links)", L=3000,
    C1=1.0)
run("2x UNP rug aan rug + plaat onder", [
    {"type": "UNP", "profiel": "UNP 200", "orientatie": "Open links"},
    {"type": "UNP", "profiel": "UNP 200", "orientatie": "Open rechts", "plaatsing": "Rechts tegen", "ref": 1},
    {"type": "Plaat", "b": 250, "t": 12, "plaatsing": "Onder", "ref": 1, "dy": 37.5}])
run("Gelaste koker uit 4 platen (klasse 4 verwacht)", [
    {"type": "Plaat", "b": 400, "t": 6},
    {"type": "Plaat", "b": 500, "t": 4, "orientatie": "Verticaal", "plaatsing": "Handmatig",
     "dy": -198, "dz": -256},
    {"type": "Plaat", "b": 500, "t": 4, "orientatie": "Verticaal", "plaatsing": "Handmatig",
     "dy": 198, "dz": -256},
    {"type": "Plaat", "b": 400, "t": 6, "plaatsing": "Handmatig", "dy": 0, "dz": -509}],
    systeem="Ingeklemd - ingeklemd", kip_verhinderd=True)
R = run("RHS + zijplaten + 2 velden", [
    {"type": "RHS_warm", "profiel": "RHS 300x200x10"},
    {"type": "Plaat", "b": 200, "t": 10, "orientatie": "Verticaal", "plaatsing": "Links tegen", "ref": 1},
    {"type": "Plaat", "b": 200, "t": 10, "orientatie": "Verticaal", "plaatsing": "Rechts tegen", "ref": 1},
    {"type": "CHS", "profiel": "CHS 219.1x8", "plaatsing": "Onder", "ref": 1}],
    systeem="Doorgaande ligger 2 gelijke velden", puntlasten=[{"x": 3000, "G": 20, "Q": 30}])
excel_rapport.schrijf_rapport(R, "test_rapport.xlsx")
print("rapport ok")
