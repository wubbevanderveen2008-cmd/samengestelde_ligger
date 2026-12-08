"""Rapport in Excel: samenvatting, doorsnede, classificatie, krachtsverloop, stappen."""
import math
import os
import tempfile
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image as XLImage
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter

import normen as nm
import tekening

BLAUW = PatternFill("solid", fgColor="1F4E78")
KOP = PatternFill("solid", fgColor="D9E1F2")
GROEN = PatternFill("solid", fgColor="C6EFCE")
ROOD = PatternFill("solid", fgColor="FFC7CE")
DUN = Side(style="thin", color="A6A6A6")
RAND = Border(left=DUN, right=DUN, top=DUN, bottom=DUN)


def _titel(ws, tekst, rij=1):
    ws.cell(rij, 1, tekst).font = Font(size=15, bold=True, color="1F4E78")


def _kop(ws, rij, koppen, start=1):
    for j, k in enumerate(koppen, start=start):
        c = ws.cell(rij, j, k)
        c.font = Font(bold=True)
        c.fill = KOP
        c.border = RAND
        c.alignment = Alignment(wrap_text=True, vertical="center")


def _sectie(ws, rij, tekst, breedte=8):
    ws.cell(rij, 1, tekst).font = Font(bold=True, color="FFFFFF")
    for c in range(1, breedte + 1):
        ws.cell(rij, c).fill = BLAUW


def _breedtes(ws, w):
    for i, b in enumerate(w, start=1):
        ws.column_dimensions[get_column_letter(i)].width = b


def _r(x, n=1):
    if x is None:
        return None
    if isinstance(x, float) and (math.isinf(x) or math.isnan(x)):
        return "-"
    return round(x, n)


def schrijf_rapport(R, pad):
    wb = Workbook()
    tmp = tempfile.mkdtemp()
    f1 = os.path.join(tmp, "doorsnede.png")
    f2 = os.path.join(tmp, "krachten.png")
    tekening.figuur_doorsnede(R, f1)
    tekening.figuur_krachten(R, f2)
    _samenvatting(wb.active, R, f1)
    _doorsnede(wb.create_sheet("Doorsnede"), R, f1)
    _classificatie(wb.create_sheet("Classificatie"), R)
    _krachten(wb.create_sheet("Krachtsverloop"), R, f2)
    _stappen(wb.create_sheet("Berekening"), R)
    _invoer(wb.create_sheet("Invoer (kopie)"), R)
    wb.save(pad)
    return pad


# ------------------------------------------------------------------ bladen
def _samenvatting(ws, R, img):
    inv, eig = R["invoer"], R["eig"]
    ws.title = "Samenvatting"
    _breedtes(ws, [44, 30, 12, 12, 9, 8, 12, 60])
    _titel(ws, "RAPPORT SAMENGESTELDE STALEN LIGGER")
    info = [("Project", inv["project"]), ("Onderdeel", inv["positie"]),
            ("Opsteller", inv["opsteller"]), ("Datum", inv["datum"]),
            ("Doorsnede", " + ".join("%d: %s" % (d.nr, d.vorm.naam) for d in R["delen"])),
            ("Systeem", "%s, L = %.0f mm%s" % (inv["systeem"], inv["L"],
                                               ", Lo = %.0f mm" % inv["Lo"] if inv["Lo"] else "")),
            ("Gevolgklasse / categorie", "%s / %s (psi0 = %.2f)" % (inv["cc"], inv["categorie"], inv["psi0"])),
            ("Belasting", "q_G = %.2f kN/m (incl. e.g. %.2f), q_Q = %.2f kN/m, %d puntlast(en)" % (
                R["qG_tot"], eig["eigengewicht"] if inv["eigengewicht"] else 0, inv["qQ"],
                len(inv["puntlasten"])))]
    r = 3
    for a, b in info:
        ws.cell(r, 1, a).font = Font(bold=True)
        ws.cell(r, 2, b)
        r += 1
    r += 1
    c = ws.cell(r, 1, "EINDCONCLUSIE: " + ("VOLDOET" if R["voldoet"] else "VOLDOET NIET"))
    c.font = Font(size=14, bold=True, color="006100" if R["voldoet"] else "9C0006")
    c.fill = GROEN if R["voldoet"] else ROOD
    ws.cell(r, 2, "maatgevende U.C. = %.3f" % R["max_uc"]).font = Font(bold=True)
    r += 2
    _sectie(ws, r, "TOETSINGEN")
    r += 1
    _kop(ws, r, ["Toets", "Artikel", "Ed", "Rd", "Eenheid", "U.C.", "Resultaat", "Toelichting"])
    r += 1
    r0 = r
    for t in R["toetsen"]:
        vals = [t["naam"], t["artikel"], _r(t["Ed"], 2), _r(t["Rd"], 2), t["eenheid"],
                _r(t["uc"], 3), "OK" if t["ok"] else "NIET OK", t["opm"]]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(r, j, v)
            c.border = RAND
        ws.cell(r, 7).fill = GROEN if t["ok"] else ROOD
        r += 1
    ws.conditional_formatting.add("F%d:F%d" % (r0, r - 1),
                                  CellIsRule(operator="greaterThan", formula=["1"], fill=ROOD))
    r += 1
    if R["meldingen"]:
        _sectie(ws, r, "MELDINGEN")
        r += 1
        for m in R["meldingen"]:
            ws.cell(r, 1, m).font = Font(color="9C0006")
            r += 1
    r += 1
    im = XLImage(img)
    im.width, im.height = 480, 400
    ws.add_image(im, "B%d" % (r))


def _doorsnede(ws, R, img):
    eig = R["eig"]
    _breedtes(ws, [8, 30, 12, 12, 10, 10, 10, 10, 10, 12])
    _titel(ws, "DOORSNEDE-EIGENSCHAPPEN")
    r = 3
    _sectie(ws, r, "ONDERDELEN", 10)
    r += 1
    _kop(ws, r, ["Nr", "Onderdeel", "Orientatie", "Staal", "t,max [mm]", "fy [N/mm2]",
                 "fu [N/mm2]", "A [mm2]", "z,zw [mm]", "Av [mm2]"])
    r += 1
    for d in R["delen"]:
        for j, v in enumerate([d.nr, d.vorm.naam, getattr(d.vorm, "orientatie", ""), d.staal,
                               d.vorm.tmax, d.fy, d.fu, _r(d.A_, 0), _r(d.zc_, 1),
                               _r(d.vorm.Av, 0)], start=1):
            ws.cell(r, j, v).border = RAND
        r += 1
    r += 1
    _sectie(ws, r, "SAMENGESTELDE DOORSNEDE (z = 0 aan onderzijde)", 10)
    r += 1
    rijen = [
        ("Hoogte h", eig["h"], "mm"), ("Breedte b", eig["b"], "mm"),
        ("Oppervlakte A", eig["A"], "mm2"), ("Massa", eig["massa"], "kg/m"),
        ("Eigen gewicht", eig["eigengewicht"], "kN/m"),
        ("Elastische neutrale lijn z_el", eig["zel"], "mm"),
        ("Plastische neutrale lijn z_pl", eig["zpl"], "mm"),
        ("Iy", eig["Iy"] / 1e4, "cm4"), ("Iz", eig["Iz"] / 1e4, "cm4"),
        ("Wel,y boven", eig["Wel_boven"] / 1e3, "cm3"), ("Wel,y onder", eig["Wel_onder"] / 1e3, "cm3"),
        ("Wpl,y (t.o.v. fy,min = %d)" % eig["fy_ref"], eig["Wpl"] / 1e3, "cm3"),
        ("Wel,z", eig["Wel_z"] / 1e3, "cm3"), ("Wpl,z", eig["Wpl_z"] / 1e3, "cm3"),
        ("Mel (zonder gamma)", eig["Mel"] / 1e6, "kNm"), ("Mpl (zonder gamma)", eig["Mpl"] / 1e6, "kNm"),
        ("Afschuifoppervlak Av", eig["Av"], "mm2"),
        ("Torsieconstante It", eig["It"] / 1e4, "cm4"), ("Welvingsconstante Iw", eig["Iw"] / 1e6, "cm6"),
        ("Dwarskrachtcentrum z_s", eig["zs"], "mm"),
        ("Iz deel boven e.n.l.", eig["Iz_boven"] / 1e4, "cm4"),
        ("Iz deel onder e.n.l.", eig["Iz_onder"] / 1e4, "cm4"),
        ("Klasse positief moment", R["klasse_pos"], "-"),
        ("Klasse negatief moment", R["klasse_neg"], "-"),
    ]
    for a, v, e in rijen:
        ws.cell(r, 2, a)
        ws.cell(r, 3, _r(v, 2) if isinstance(v, float) else v)
        ws.cell(r, 4, e)
        r += 1
    im = XLImage(img)
    im.width, im.height = 520, 430
    ws.add_image(im, "F%d" % (r - len(rijen)))


def _classificatie(ws, R):
    _breedtes(ws, [8, 28, 10, 10, 10, 8, 10, 10, 10, 8, 40])
    _titel(ws, "CLASSIFICATIE PLAATVELDEN - NEN-EN 1993-1-1 tabel 5.2")
    r = 3
    for teken, rijen, kl in ((+1, R["class_pos"], R["klasse_pos"]),
                             (-1, R["class_neg"], R["klasse_neg"])):
        _sectie(ws, r, "%s MOMENT (druk %s)  ->  doorsnedeklasse %d" % (
            "POSITIEF" if teken > 0 else "NEGATIEF", "boven" if teken > 0 else "onder", kl), 11)
        r += 1
        _kop(ws, r, ["Nr", "Element", "c [mm]", "t [mm]", "c/t", "eps", "grens kl.1",
                     "grens kl.2", "grens kl.3", "Klasse", "Toelichting"])
        r += 1
        for x in rijen:
            vals = [x["onderdeel"], x["element"], _r(x["c"], 1), _r(x["t"], 1), _r(x["ct"], 2),
                    _r(x["eps"], 3), _r(x["lim1"], 1), _r(x["lim2"], 1), _r(x["lim3"], 1),
                    x["klasse"], x["opm"]]
            for j, v in enumerate(vals, start=1):
                ws.cell(r, j, v).border = RAND
            if x["klasse"] == 4:
                ws.cell(r, 10).fill = ROOD
            r += 1
        r += 1


def _krachten(ws, R, img):
    _breedtes(ws, [10, 13, 13, 13, 13, 12, 12, 12])
    _titel(ws, "KRACHTSVERLOOP (UGT) EN DOORBUIGING (BGT, karakteristiek)")
    r = 3
    _sectie(ws, r, "Reacties karakteristiek", 8)
    r += 1
    _kop(ws, r, ["x [mm]", "R_G [kN]", "R_Q [kN]", "M_G [kNm]", "M_Q [kNm]"])
    r += 1
    for (xs, FG, MG), (_, FQ, MQ) in zip(R["rG"]["reacties"], R["rQ"]["reacties"]):
        for j, v in enumerate([xs, _r(FG / 1e3, 2), _r(FQ / 1e3, 2), _r(MG / 1e6, 2),
                               _r(MQ / 1e6, 2)], start=1):
            ws.cell(r, j, v).border = RAND
        r += 1
    r += 1
    namen = list(R["uitv"])
    koppen = ["x [mm]"] + ["M_Ed %s [kNm]" % n for n in namen] + \
             ["V_Ed %s [kN]" % n for n in namen] + ["w G+Q [mm]", "w Q [mm]"]
    _kop(ws, r, koppen)
    kop_rij = r
    r += 1
    x = R["rG"]["x"]
    stap = max(1, len(x) // 100)
    idx = list(range(0, len(x), stap))
    if idx[-1] != len(x) - 1:
        idx.append(len(x) - 1)
    for i in idx:
        vals = [round(float(x[i]), 1)]
        vals += [round(float(R["uitv"][n]["M"][i]) / 1e6, 2) for n in namen]
        vals += [round(float(R["uitv"][n]["V"][i]) / 1e3, 2) for n in namen]
        vals += [round(float(R["rG"]["w"][i] + R["rQ"]["w"][i]), 2), round(float(R["rQ"]["w"][i]), 2)]
        for j, v in enumerate(vals, start=1):
            ws.cell(r, j, v)
        r += 1
    eind = r - 1
    xref = Reference(ws, min_col=1, min_row=kop_rij + 1, max_row=eind)
    for titel, cols, pos, ylab in (("Momentlijn M_Ed", range(2, 2 + len(namen)), "K3", "kNm"),
                                   ("Dwarskrachtlijn V_Ed", range(2 + len(namen), 2 + 2 * len(namen)), "K20", "kN"),
                                   ("Doorbuiging (kar.)", range(2 + 2 * len(namen), 4 + 2 * len(namen)), "K37", "mm")):
        ch = ScatterChart()
        ch.title = titel
        ch.style = 13
        ch.x_axis.title = "x [mm]"
        ch.y_axis.title = ylab
        for c in cols:
            s = Series(Reference(ws, min_col=c, min_row=kop_rij, max_row=eind), xref,
                       title_from_data=True)
            s.marker.symbol = "none"
            ch.series.append(s)
        if titel != "Dwarskrachtlijn V_Ed":
            ch.y_axis.scaling.orientation = "maxMin"
        ch.height, ch.width = 7.5, 16
        ws.add_chart(ch, pos)
    im = XLImage(img)
    im.width, im.height = 640, 560
    ws.add_image(im, "K55")


def _stappen(ws, R):
    _breedtes(ws, [62, 34, 60])
    _titel(ws, "BEREKENINGSSTAPPEN")
    inv, eig = R["invoer"], R["eig"]
    r = 3
    _sectie(ws, r, "MATERIAAL EN FACTOREN", 3)
    r += 1
    for a, b, c in [("E / G", "NEN-EN 1993-1-1 3.2.6", "%d / %d N/mm2" % (nm.E, nm.G)),
                    ("gamma_M0 / gamma_M1 / gamma_M2", "NB 6.1 / 1993-1-8 NB",
                     "%.2f / %.2f / %.2f" % (inv["gM0"], inv["gM1"], inv["gM2"]))] + \
                   [("fy, fu onderdeel %d (%s, t = %g mm)" % (d.nr, d.staal, d.vorm.tmax),
                     "NEN-EN 1993-1-1 tabel 3.1", "fy = %d, fu = %d N/mm2, eps = %.3f" % (d.fy, d.fu, d.eps))
                    for d in R["delen"]]:
        ws.append([a, b, c])
        r += 1
    r += 1
    ws.cell(r, 1, "")
    _sectie(ws, r, "WEERSTANDEN EN COMBINATIES", 3)
    r += 1
    for a, b, c in R["stappen"]:
        ws.cell(r, 1, a)
        ws.cell(r, 2, b)
        ws.cell(r, 3, c)
        r += 1
    r += 1
    _sectie(ws, r, "UITERSTE WAARDEN UGT", 3)
    r += 1
    for a, c in [("M_Ed+ (max)", "%.2f kNm" % (R["MEd_pos"] / 1e6)),
                 ("M_Ed- (min)", "%.2f kNm" % (R["MEd_neg"] / 1e6)),
                 ("|V_Ed| (max)", "%.2f kN" % (R["VEd"] / 1e3))]:
        ws.cell(r, 1, a)
        ws.cell(r, 3, c)
        r += 1
    r += 1
    _sectie(ws, r, "KIP - NEN-EN 1993-1-1 6.3.2.3 + NCCI SN003", 3)
    r += 1
    if not R["kip"]:
        ws.cell(r, 1, "Kip verhinderd of geen druk in de betreffende flens -> niet maatgevend")
        r += 1
    if inv.get("C1_opm"):
        ws.cell(r, 1, inv["C1_opm"]).font = Font(color="9C0006")
        r += 1
    for k in R["kip"]:
        rij = [
            ("Moment", "", "positief (druk boven)" if k["teken"] > 0 else "negatief (druk onder)"),
            ("Kiplengte L_kip", "", "%.0f mm" % k["L"]),
            ("C1 / C2 / C3", "SN003 (k = kw = 1)", "%.3f / %.3f / %.3f" % (k["C1"], k["C2"], k["C3"])),
            ("beta_f = Iz,druk / (Iz,druk + Iz,trek)", "", "%.3f" % k["beta_f"]),
            ("z_j = 0,8(2beta_f - 1) hs/2  (1,0 bij beta_f < 0,5)", "", "%.1f mm (hs = %.1f mm)" % (k["zj"], eig["hs"])),
            ("z_g = z_a - z_s (positief naar drukflens)", "", "%.1f mm" % k["zg"]),
            ("Iz / It / Iw", "", "%.4g mm4 / %.4g mm4 / %.4g mm6" % (eig["Iz"], eig["It"], eig["Iw"])),
            ("Mcr = C1 pi2 E Iz / L2 [sqrt(Iw/Iz + L2 G It/(pi2 E Iz) + (C2 zg - C3 zj)2) - (C2 zg - C3 zj)]",
             "SN003 vgl. (1)", "%.1f kNm" % (k["Mcr"] / 1e6)),
            ("lambda_LT = sqrt(Wy fy / Mcr)", "6.3.2.2", "%.3f" % k["lam"]),
            ("Kipkromme / alpha_LT", "tabel 6.5 / 6.3", "%s / %.2f" % (k["kromme"], k["alpha"])),
            ("chi_LT (lambda_LT,0 = 0,4; beta = 0,75)", "6.3.2.3 (6.57)", "%.3f" % k["chi0"]),
            ("f = 1 - 0,5(1 - kc)[1 - 2(lambda - 0,8)2], kc = 1/sqrt(C1)", "6.3.2.3 (6.58)", "%.3f" % k["f"]),
            ("chi_LT,mod", "6.3.2.3", "%.3f" % k["chi"]),
            ("Mb,Rd = chi_LT,mod Wy fy / gamma_M1", "6.3.2.1 (6.55)", "%.1f kNm" % (k["MbRd"] / 1e6)),
            ("M_Ed", "", "%.1f kNm" % (k["MEd"] / 1e6)),
        ]
        for a, b, c in rij:
            ws.cell(r, 1, a)
            ws.cell(r, 2, b)
            ws.cell(r, 3, c)
            r += 1
        r += 1
    _sectie(ws, r, "LASSEN - NEN-EN 1993-1-8 4.5.3.3", 3)
    r += 1
    for l in R["lassen"]:
        for a, b, c in [
            ("Onderdeel %d aan %s (%s contact op %s = %.1f mm)" % (
                l["onderdeel"], l["aan"], "horizontaal" if l["richting"] == "h" else "verticaal",
                "z" if l["richting"] == "h" else "y", l["coord"]), "", ""),
            ("S (statisch moment afschuivend deel t.o.v. e.n.l.)", "", "%.0f mm3" % l["S"]),
            ("v_Ed = V_Ed S / Iy", "", "%.1f N/mm totaal -> %.1f N/mm per las (%d lassen)" % (
                l["v"], l["vEd"], l["n"])),
            ("Fw,Rd = a fu / (sqrt(3) beta_w gamma_M2)", "(4.3)/(4.4)",
             "%.1f N/mm  (a = %g, fu = %d, beta_w = %.2f)" % (l["FwRd"], l["a"], l["fu"], l["bw"])),
        ]:
            ws.cell(r, 1, a)
            ws.cell(r, 2, b)
            ws.cell(r, 3, c)
            r += 1
        r += 1
    _sectie(ws, r, "DOORBUIGING (BGT) - NEN-EN 1990 NB A1.4", 3)
    r += 1
    for dbg in R["doorbuiging"]:
        ws.cell(r, 1, "%s (L_ref = %.0f mm)" % (dbg["gebied"], dbg["Lref"]))
        ws.cell(r, 3, "u_max = %.2f mm (netto %.2f) <= %.2f ; u_bij = %.2f <= %.2f mm" % (
            dbg["w_tot"], dbg["w_netto"], dbg["lim_tot"], dbg["w_bij"], dbg["lim_bij"]))
        r += 1
    r += 1
    _sectie(ws, r, "NORMEN", 3)
    r += 1
    for a, b in nm.NORMVERWIJZINGEN:
        ws.cell(r, 1, a)
        ws.cell(r, 3, b)
        r += 1


def _invoer(ws, R):
    inv = R["invoer"]
    _breedtes(ws, [32, 40])
    _titel(ws, "INVOER (kopie)")
    r = 3
    for k, v in inv.items():
        if k in ("onderdelen", "puntlasten"):
            continue
        ws.cell(r, 1, k)
        ws.cell(r, 2, str(v))
        r += 1
    r += 1
    for p in inv["puntlasten"]:
        ws.cell(r, 1, "puntlast")
        ws.cell(r, 2, "x = %g mm, G = %g kN, Q = %g kN" % (p["x"], p["G"], p["Q"]))
        r += 1
    r += 1
    for o in inv["onderdelen"]:
        ws.cell(r, 1, "onderdeel %s" % o.get("nr"))
        ws.cell(r, 2, ", ".join("%s=%s" % (k, v) for k, v in o.items() if v not in (None, "")))
        r += 1
