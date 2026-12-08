"""
Excel-invoerbestand ('backend'): aanmaken en inlezen.
Alles wat de gebruiker moet invullen staat op het blad 'Invoer'.
"""
import datetime
import math
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.utils import get_column_letter

import normen as nm
import profielen as pf
import ligger as lg
import geometrie as g

BLAUW = PatternFill("solid", fgColor="1F4E78")
INVUL = PatternFill("solid", fgColor="FFF2CC")
KOP = PatternFill("solid", fgColor="D9E1F2")
DUN = Side(style="thin", color="A6A6A6")
RAND = Border(left=DUN, right=DUN, top=DUN, bottom=DUN)

MAX_ONDERDELEN = 10
MAX_PUNTLASTEN = 6

# key, label, standaard, eenheid, toelichting, keuzelijst
VELDEN = [
    ("__kop", "1. PROJECT"),
    ("project", "Projectnaam", "Voorbeeldproject", "", "Vrij in te vullen", None),
    ("positie", "Onderdeel / positie", "Ligger L1", "", "", None),
    ("opsteller", "Opsteller", "", "", "", None),
    ("datum", "Datum", datetime.date.today().strftime("%d-%m-%Y"), "", "", None),
    ("__kop", "2. NORMEN EN FACTOREN"),
    ("cc", "Gevolgklasse", "CC2", "", "NEN-EN 1990 NB tabel B1: CC1 (beperkt), CC2 (woning/kantoor), CC3 (groot)", "=Lijsten!$D$2:$D$4"),
    ("categorie", "Belastingcategorie veranderlijk", "B - Kantoren", "", "NEN-EN 1990 NB tabel A1.1 -> psi-factoren", "=Lijsten!$F$2:$F$11"),
    ("psi0", "psi0 (leeg = volgens categorie)", None, "-", "Alleen invullen als je wilt afwijken van de NB-tabel", None),
    ("gM0", "gamma_M0", 1.00, "-", "NEN-EN 1993-1-1 NB 6.1: 1,00", None),
    ("gM1", "gamma_M1", 1.00, "-", "NEN-EN 1993-1-1 NB 6.1: 1,00", None),
    ("gM2", "gamma_M2", 1.25, "-", "NEN-EN 1993-1-8 NB 2.2: 1,25 (lassen)", None),
    ("__kop", "3. LIGGER EN KIP"),
    ("systeem", "Statisch systeem", "Ligger op 2 steunpunten", "", "Kies uit de lijst", "=Lijsten!$J$2:$J$7"),
    ("L", "Overspanning L", 6000, "mm", "Bij uitkraging: lengte uitkraging. Bij 2 velden: lengte per veld", None),
    ("Lo", "Lengte overstek Lo", 0, "mm", "Alleen voor 'Ligger op 2 steunpunten met overstek'", None),
    ("kip", "Kip verhinderd?", "Nee", "", "Ja = drukflens doorgaand gesteund (vloer, gaordingen e.d.)", "\"Ja,Nee\""),
    ("L_kip", "Kiplengte L_kip (leeg = L)", None, "mm", "Afstand tussen zijdelingse steunen van de drukzone", None),
    ("momentlijn", "Momentverloop (voor C1, C2, C3)", "Gelijkmatig verdeeld", "", "Kies 'Handmatig' om C1..C3 zelf in te vullen", "\"Gelijkmatig verdeeld,Puntlast midden,Constant moment,Handmatig\""),
    ("C1", "C1 (alleen bij Handmatig)", None, "-", "NCCI SN003; k = kw = 1", None),
    ("C2", "C2 (alleen bij Handmatig)", None, "-", "", None),
    ("C3", "C3 (alleen bij Handmatig)", None, "-", "", None),
    ("aangrijping", "Aangrijpingspunt belasting", "Bovenzijde", "", "Bovenzijde = destabiliserend (meest ongunstig)", "\"Bovenzijde,Dwarskrachtcentrum,Onderzijde\""),
    ("kipkromme", "Kipkromme", "Auto", "", "Auto = gelaste doorsnede: h/b<=2 -> c, h/b>2 -> d (tabel 6.5)", "\"Auto,a,b,c,d\""),
    ("__kop", "4. BELASTINGEN (karakteristiek)"),
    ("eigengewicht", "Eigen gewicht ligger automatisch?", "Ja", "", "A x 78,5 kN/m3 (NEN-EN 1991-1-1)", "\"Ja,Nee\""),
    ("qG", "Extra permanente last q_G,k", 5.0, "kN/m", "Gelijkmatig verdeeld over de hele lengte", None),
    ("qQ", "Veranderlijke last q_Q,k", 10.0, "kN/m", "Gelijkmatig verdeeld over de hele lengte", None),
    ("__puntlasten", "Puntlasten"),
    ("__kop", "5. BRUIKBAARHEID"),
    ("f_tot", "Doorbuigingseis u_max / L", nm.DOORBUIGING_TOT, "-", "NEN-EN 1990 NB A1.4: vloeren 0,004; daken 0,004", None),
    ("f_bij", "Doorbuigingseis u_bij / L", nm.DOORBUIGING_BIJ, "-", "NEN-EN 1990 NB A1.4: vloeren 0,003", None),
    ("zeeg", "Zeeg (toog) w_c", 0, "mm", "Wordt afgetrokken van u_max in de velden", None),
    ("__onderdelen", "6. DOORSNEDE-ONDERDELEN"),
]

KOLOMMEN = [  # key, kop, breedte
    ("nr", "Nr", None), ("actief", "Actief", None), ("type", "Type", None),
    ("profiel", "Profiel", None), ("b", "b [mm]", None), ("h", "h [mm]", None),
    ("t", "t / tw [mm]", None), ("tf", "tf [mm]", None), ("orientatie", "Orientatie", None),
    ("plaatsing", "Plaatsing", None), ("ref", "Ref.nr", None), ("dy", "dy [mm]", None),
    ("dz", "dz [mm]", None), ("staal", "Staalsoort", None), ("las_a", "Las a [mm]", None),
    ("las_n", "Aantal lasnaden", None), ("opm", "Opmerking", None),
]
PLAATSINGEN = ["Stapel", "Onder", "Boven op", "Links tegen", "Rechts tegen", "Handmatig"]

VOORBEELD = [
    {"actief": "Ja", "type": "SHS_warm", "profiel": "SHS 200x10", "orientatie": "Staand",
     "plaatsing": "Stapel", "staal": "S355", "opm": "Koker (bovenste deel)"},
    {"actief": "Ja", "type": "Plaat", "b": 300, "t": 15, "orientatie": "Horizontaal",
     "plaatsing": "Stapel", "staal": "S355", "las_a": 5, "las_n": 2,
     "opm": "Plaat onder de koker, 2 hoeklassen"},
]


# ====================================================================== maken
def maak_invoerbestand(pad):
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoer"
    _lijsten(wb)
    _invoerblad(ws)
    _profielenblad(wb)
    _toelichting(wb)
    wb.save(pad)
    return pad


def _lijsten(wb):
    ls = wb.create_sheet("Lijsten")
    ls["A1"] = "Type"
    for i, t in enumerate(pf.TYPES, start=2):
        ls.cell(i, 1, t)
        ls.cell(i, 2, pf.TYPES[t])
    ls["D1"] = "Gevolgklasse"
    for i, k in enumerate(nm.GEVOLGKLASSEN, start=2):
        ls.cell(i, 4, k)
    ls["F1"], ls["G1"], ls["H1"], ls["I1"] = "Categorie", "psi0", "psi1", "psi2"
    for i, (k, v) in enumerate(nm.CATEGORIEEN.items(), start=2):
        ls.cell(i, 6, k)
        for j, p in enumerate(v):
            ls.cell(i, 7 + j, p)
    ls["J1"] = "Systeem"
    for i, k in enumerate(lg.SYSTEMEN, start=2):
        ls.cell(i, 10, k)
    ls["K1"] = "Orientatie"
    for i, k in enumerate(pf.ORIENTATIES, start=2):
        ls.cell(i, 11, k)
    ls["L1"] = "Plaatsing"
    for i, k in enumerate(PLAATSINGEN, start=2):
        ls.cell(i, 12, k)
    ls["M1"] = "Staal"
    for i, k in enumerate(nm.STAALSOORTEN, start=2):
        ls.cell(i, 13, k)
    col = 15
    for t in pf.TYPES:
        lijst = pf.profiel_lijst(t) or ["(eigen maten)"]
        ls.cell(1, col, t)
        for i, p in enumerate(lijst, start=2):
            ls.cell(i, col, p)
        L = get_column_letter(col)
        wb.defined_names["L_" + t] = DefinedName(
            "L_" + t, attr_text="Lijsten!$%s$2:$%s$%d" % (L, L, len(lijst) + 1))
        col += 1
    ls.sheet_state = "hidden"


def _invoerblad(ws):
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 16
    for c in "EFGH":
        ws.column_dimensions[c].width = 10
    for c, w in zip("IJKLMNOPQ", (13, 13, 8, 9, 9, 11, 10, 14, 40)):
        ws.column_dimensions[c].width = w
    ws["A1"] = "SAMENGESTELDE STALEN LIGGER - INVOER"
    ws["A1"].font = Font(size=16, bold=True, color="1F4E78")
    ws["A2"] = ("Vul alleen de GELE cellen in. Daarna in de app op 'Bereken' klikken "
                "(of: python bereken.py <dit bestand>).")
    ws["A2"].font = Font(italic=True)
    r = 4
    for veld in VELDEN:
        key = veld[0]
        if key == "__kop" or key in ("__onderdelen",):
            r += 1
            ws.cell(r, 1, veld[1]).font = Font(bold=True, color="FFFFFF", size=12)
            for c in range(1, 18 if key == "__onderdelen" else 5):
                ws.cell(r, c).fill = BLAUW
            r += 1
            if key == "__onderdelen":
                r = _onderdelentabel(ws, r)
            continue
        if key == "__puntlasten":
            r = _puntlastentabel(ws, r)
            continue
        _, label, std, eenh, toel, keuze = veld
        ws.cell(r, 1, label)
        c = ws.cell(r, 2, std)
        c.fill = INVUL
        c.border = RAND
        ws.cell(r, 3, eenh)
        ws.cell(r, 4, toel).font = Font(italic=True, color="595959")
        if keuze:
            dv = DataValidation(type="list", formula1=keuze, allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(c)
        r += 1
    ws.freeze_panes = "A4"


def _puntlastentabel(ws, r):
    ws.cell(r, 1, "Puntlasten (x vanaf linker einde)").font = Font(bold=True)
    for j, kop in enumerate(["x [mm]", "G,k [kN]", "Q,k [kN]"], start=2):
        c = ws.cell(r, j, kop)
        c.font = Font(bold=True)
        c.fill = KOP
    r += 1
    for i in range(MAX_PUNTLASTEN):
        ws.cell(r, 1, "Puntlast %d" % (i + 1))
        for j in range(2, 5):
            c = ws.cell(r, j)
            c.fill = INVUL
            c.border = RAND
        r += 1
    return r


def _onderdelentabel(ws, r):
    uitleg = [
        "Volgorde = van BOVEN naar ONDER bij plaatsing 'Stapel'. Type kiezen -> daarna Profiel uit de lijst.",
        "Plaat: b = breedte, t = dikte, orientatie Horizontaal/Verticaal. Eigen_I: h, b, tw (kolom t), tf. Eigen_koker: h, b, t.",
        "Plaatsing: Stapel (onder vorige stapeldeel) | Onder/Boven op/Links tegen/Rechts tegen onderdeel 'Ref.nr' | "
        "Handmatig: midden op (dy, dz) t.o.v. bovenkant-midden van onderdeel 1.",
        "Las: hoeklas waarmee DIT onderdeel aan de eerdere onderdelen vastzit (keeldoorsnede a, aantal lasnaden).",
    ]
    for u in uitleg:
        ws.cell(r, 1, u).font = Font(italic=True, color="595959")
        r += 1
    for j, (key, kop, _) in enumerate(KOLOMMEN, start=1):
        c = ws.cell(r, j, kop)
        c.font = Font(bold=True)
        c.fill = KOP
        c.border = RAND
        c.alignment = Alignment(wrap_text=True, horizontal="center")
    ws.cell(r, 1).value = "Nr"
    kop_rij = r
    r += 1
    dv_type = DataValidation(type="list", formula1="=Lijsten!$A$2:$A$%d" % (len(pf.TYPES) + 1))
    dv_or = DataValidation(type="list", formula1="=Lijsten!$K$2:$K$%d" % (len(pf.ORIENTATIES) + 1))
    dv_pl = DataValidation(type="list", formula1="=Lijsten!$L$2:$L$%d" % (len(PLAATSINGEN) + 1))
    dv_st = DataValidation(type="list", formula1="=Lijsten!$M$2:$M$%d" % (len(nm.STAALSOORTEN) + 1))
    dv_ja = DataValidation(type="list", formula1="\"Ja,Nee\"")
    for dv in (dv_type, dv_or, dv_pl, dv_st, dv_ja):
        ws.add_data_validation(dv)
    for i in range(MAX_ONDERDELEN):
        rij = VOORBEELD[i] if i < len(VOORBEELD) else {"actief": "Nee"}
        ws.cell(r, 1, i + 1).alignment = Alignment(horizontal="center")
        for j, (key, _, _) in enumerate(KOLOMMEN[1:], start=2):
            c = ws.cell(r, j, rij.get(key))
            c.fill = INVUL
            c.border = RAND
        dv_ja.add(ws.cell(r, 2))
        dv_type.add(ws.cell(r, 3))
        dv_prof = DataValidation(type="list", formula1='INDIRECT("L_"&$C$%d)' % r,
                                 allow_blank=True, showErrorMessage=False)
        ws.add_data_validation(dv_prof)
        dv_prof.add(ws.cell(r, 4))
        dv_or.add(ws.cell(r, 9))
        dv_pl.add(ws.cell(r, 10))
        dv_st.add(ws.cell(r, 14))
        r += 1
    return r


def _basis(v):
    A, Qy, Qz, Jyy, Jzz, _ = g.som_integralen(v.polys)
    zc, yc = Qz / A, Qy / A
    Iy, Iz = Jzz - A * zc ** 2, Jyy - A * yc ** 2
    y0, y1, z0, z1 = g.bbox(v.polys)
    Wpl = 0.0
    for teken, pts in v.polys:
        for boven in (True, False):
            p = g.clip(pts, "z", zc, boven)
            if len(p) >= 3:
                a, _, qz, *_ = g.integralen(p)
                Wpl += teken * abs(qz - zc * a)
    return A, Iy, Iz, Iy / max(z1 - zc, zc - z0), Wpl


def _profielenblad(wb):
    ws = wb.create_sheet("Profielen")
    kop = ["Type", "Profiel", "h [mm]", "b [mm]", "tw/t [mm]", "tf [mm]", "r/ro [mm]", "A [cm2]",
           "G [kg/m]", "Iy [cm4]", "Wel,y [cm3]", "Wpl,y [cm3]", "Iz [cm4]", "It [cm4]"]
    ws.append(["PROFIELBIBLIOTHEEK - eigenschappen berekend uit de geometrie (controleer met tabellenboek)"])
    ws["A1"].font = Font(bold=True, size=13, color="1F4E78")
    ws.append(kop)
    for c in ws[2]:
        c.font = Font(bold=True)
        c.fill = KOP
    for t in pf.TYPES:
        for p in pf.profiel_lijst(t):
            v = pf.maak_vorm(t, p)
            A, Iy, Iz, Wel, Wpl = _basis(v)
            h, b, tw, tf, r = pf.profiel_maten(t, p)
            ws.append([t, p, h, b, tw, tf, r, round(A / 100, 2), round(A * 7850e-6, 1),
                       round(Iy / 1e4, 1), round(Wel / 1e3, 1), round(Wpl / 1e3, 1),
                       round(Iz / 1e4, 1), round(v.It / 1e4, 2)])
    for i, w in enumerate([10, 18] + [10] * 12, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "C3"
    ws.auto_filter.ref = "A2:N%d" % ws.max_row


def _toelichting(wb):
    ws = wb.create_sheet("Toelichting")
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 110
    regels = [
        ("WERKWIJZE", ""),
        ("1", "Vul het blad 'Invoer' in (gele cellen). Keuzelijsten staan klaar."),
        ("2", "Bouw de doorsnede op uit onderdelen: profielen, kokers, buizen, platen of eigen gelaste delen."),
        ("3", "Start de app (python app.py) of: python bereken.py Invoer.xlsx"),
        ("4", "Het rapport (Excel) bevat samenvatting, doorsnede, krachtsverloop en alle tussenstappen."),
        ("", ""),
        ("TOEGEPASTE NORMEN", ""),
    ] + list(nm.NORMVERWIJZINGEN) + [
        ("", ""),
        ("UITGANGSPUNTEN / BEPERKINGEN", ""),
        ("Buiging", "Om de sterke as (y-y), geen normaalkracht, geen torsiebelasting."),
        ("Klasse 4", "Wordt gesignaleerd maar niet berekend (geen effectieve doorsnede)."),
        ("Belasting", "Veranderlijke last over de volle lengte (geen patroonbelasting bij overstek/2 velden)."),
        ("Kip", "Mcr volgens NCCI SN003 (mono-symmetrisch), Iw = 0 voor doorsneden met kokers/buizen "
                "(conservatief), It = som van onderdelen."),
        ("M + V", "Bij VEd > 0,5 Vpl,Rd: reductie met rho x Wpl,lijf x fy (6.2.8)."),
        ("Lassen", "Schuifstroom v = VEd S / Iy over doorlopende hoeklassen, vereenvoudigde methode."),
        ("Niet getoetst", "Lijfplooi onder puntlasten/opleggingen (1993-1-5 hfst 6), trillingen, brand, vermoeiing."),
        ("Profielmaten", "Volgens Europese normreeksen; UNP met gemiddelde flensdikte. Controleer met tabellenboek."),
    ]
    for a, b in regels:
        ws.append([a, b])
        if b == "" and a:
            ws.cell(ws.max_row, 1).font = Font(bold=True, color="1F4E78", size=12)


# ====================================================================== lezen
def _num(v, std=None):
    if v is None or (isinstance(v, str) and not v.strip()):
        return std
    if isinstance(v, str):
        v = v.replace(",", ".")
    return float(v)


def lees_invoer(pad):
    wb = load_workbook(pad, data_only=True)
    ws = wb["Invoer"]
    labels = {v[1]: v[0] for v in VELDEN if not v[0].startswith("__")}
    raw = {}
    pl_rij = ond_rij = None
    for r in range(1, ws.max_row + 1):
        a = ws.cell(r, 1).value
        if a in labels:
            raw[labels[a]] = ws.cell(r, 2).value
        elif isinstance(a, str) and a.startswith("Puntlasten"):
            pl_rij = r + 1
        elif a == "Nr" and ws.cell(r, 3).value == "Type":
            ond_rij = r + 1

    pl_raw = []
    if pl_rij:
        for r in range(pl_rij, pl_rij + MAX_PUNTLASTEN):
            pl_raw.append({"x": ws.cell(r, 2).value, "G": ws.cell(r, 3).value,
                           "Q": ws.cell(r, 4).value})
    if not ond_rij:
        raise ValueError("Tabel met doorsnede-onderdelen niet gevonden op blad 'Invoer'.")
    ond_raw = []
    for r in range(ond_rij, ond_rij + MAX_ONDERDELEN):
        ond_raw.append({key: ws.cell(r, j).value for j, (key, _, _) in enumerate(KOLOMMEN, start=1)})
    return maak_inv(raw, pl_raw, ond_raw)


def maak_inv(raw, pl_raw, ond_raw):
    """Zet ruwe invoer (uit Excel of de website) om naar een gecontroleerde invoer-dict."""
    inv = {}
    for k in ("project", "positie", "opsteller", "datum"):
        inv[k] = "" if raw.get(k) is None else str(raw.get(k))
    inv["cc"] = raw.get("cc") or "CC2"
    inv["categorie"] = raw.get("categorie") or "B - Kantoren"
    inv["psi0"] = _num(raw.get("psi0"), nm.CATEGORIEEN[inv["categorie"]][0])
    for k, std in (("gM0", nm.GAMMA_M0), ("gM1", nm.GAMMA_M1), ("gM2", nm.GAMMA_M2)):
        inv[k] = _num(raw.get(k), std)
    inv["systeem"] = raw.get("systeem") or "Ligger op 2 steunpunten"
    inv["L"] = _num(raw.get("L"))
    if not inv["L"] or inv["L"] <= 0:
        raise ValueError("Vul een overspanning L > 0 in.")
    inv["Lo"] = _num(raw.get("Lo"), 0.0)
    inv["kip_verhinderd"] = str(raw.get("kip") or "Nee").lower().startswith("j")
    inv["L_kip"] = _num(raw.get("L_kip"), None) or inv["L"]
    ml = raw.get("momentlijn") or "Gelijkmatig verdeeld"
    if ml == "Handmatig":
        inv["C1"] = _num(raw.get("C1"), 1.0)
        inv["C2"] = _num(raw.get("C2"), 0.0)
        inv["C3"] = _num(raw.get("C3"), 1.0)
    else:
        inv["C1"], inv["C2"], inv["C3"] = nm.KIP_C[ml]
    if inv["systeem"] != "Ligger op 2 steunpunten" and ml != "Handmatig":
        inv["C1"], inv["C2"], inv["C3"] = 1.0, nm.KIP_C[ml][1], nm.KIP_C[ml][2]
        inv["C1_opm"] = "C1 = 1,0 (conservatief) omdat het systeem geen 2-steunpuntsligger is"
    inv["momentlijn"] = ml
    inv["aangrijping"] = raw.get("aangrijping") or "Bovenzijde"
    inv["kipkromme"] = raw.get("kipkromme") or "Auto"
    inv["eigengewicht"] = str(raw.get("eigengewicht") or "Ja").lower().startswith("j")
    inv["qG"] = _num(raw.get("qG"), 0.0)
    inv["qQ"] = _num(raw.get("qQ"), 0.0)
    inv["f_tot"] = _num(raw.get("f_tot"), nm.DOORBUIGING_TOT)
    inv["f_bij"] = _num(raw.get("f_bij"), nm.DOORBUIGING_BIJ)
    inv["zeeg"] = _num(raw.get("zeeg"), 0.0)

    inv["puntlasten"] = []
    for p in pl_raw:
        x = _num(p.get("x"))
        G_ = _num(p.get("G"), 0.0)
        Q_ = _num(p.get("Q"), 0.0)
        if x is not None and (G_ or Q_):
            inv["puntlasten"].append({"x": x, "G": G_, "Q": Q_})

    ond = []
    for i, rij in enumerate(ond_raw, start=1):
        rij = dict(rij)
        if rij.get("nr") in (None, ""):
            rij["nr"] = i
        if not str(rij.get("actief") or "").lower().startswith("j") or not rij.get("type"):
            continue
        for k in ("b", "h", "t", "tf", "dy", "dz", "las_a", "las_n"):
            rij[k] = _num(rij.get(k))
        rij["staal"] = rij.get("staal") or "S355"
        rij["orientatie"] = rij.get("orientatie") or (
            "Horizontaal" if rij["type"] == "Plaat" else "Staand")
        rij["plaatsing"] = rij.get("plaatsing") or "Stapel"
        t = rij["type"]
        if t not in pf.TYPES:
            raise ValueError("Onderdeel %s: onbekend type '%s'" % (rij["nr"], t))
        if t in ("Plaat",) and not (rij["b"] and rij["t"]):
            raise ValueError("Onderdeel %s: plaat heeft b en t nodig." % rij["nr"])
        if t == "Eigen_I" and not all(rij[k] for k in ("h", "b", "t", "tf")):
            raise ValueError("Onderdeel %s: Eigen_I heeft h, b, t (=tw) en tf nodig." % rij["nr"])
        if t == "Eigen_koker" and not all(rij[k] for k in ("h", "b", "t")):
            raise ValueError("Onderdeel %s: Eigen_koker heeft h, b en t nodig." % rij["nr"])
        if t not in ("Plaat", "Eigen_I", "Eigen_koker") and rij.get("profiel") not in pf.profiel_lijst(t):
            raise ValueError("Onderdeel %s: kies een profiel uit de lijst voor type %s." % (rij["nr"], t))
        ond.append(rij)
    if not ond:
        raise ValueError("Geen actieve doorsnede-onderdelen gevonden.")
    # Ref.nr verwijst naar het Nr in de tabel -> omzetten naar volgnummer van actieve delen
    nrs = [int(o["nr"]) for o in ond]
    for o in ond:
        if o.get("ref") not in (None, ""):
            try:
                o["ref"] = nrs.index(int(float(o["ref"]))) + 1
            except ValueError:
                raise ValueError("Onderdeel %s: Ref.nr %s is geen actief onderdeel." % (o["nr"], o["ref"]))
    inv["onderdelen"] = ond
    return inv
