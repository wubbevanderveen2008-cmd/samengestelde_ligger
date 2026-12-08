"""
Profielbibliotheek + vormgenerator.

Maten (h, b, tw, tf, r) volgens de Europese normreeksen:
    IPE (EN 10365), HEA/HEB/HEM (EN 10365), UNP (EN 10365, tapse flens -> gemiddelde tf),
    SHS/RHS warmgevormd (EN 10210-2), SHS/RHS koudgevormd (EN 10219-2), CHS (EN 10210/10219).
Doorsnede-eigenschappen worden exact uit de geometrie berekend (met afrondingsstralen).
Controleer bij twijfel de maten met het tabellenboek/de leverancier.
"""
import math
import geometrie as g

# ------------------------------------------------------------- maattabellen
# naam: (h, b, tw, tf, r)
IPE = {
    80: (80, 46, 3.8, 5.2, 5), 100: (100, 55, 4.1, 5.7, 7), 120: (120, 64, 4.4, 6.3, 7),
    140: (140, 73, 4.7, 6.9, 7), 160: (160, 82, 5.0, 7.4, 9), 180: (180, 91, 5.3, 8.0, 9),
    200: (200, 100, 5.6, 8.5, 12), 220: (220, 110, 5.9, 9.2, 12), 240: (240, 120, 6.2, 9.8, 15),
    270: (270, 135, 6.6, 10.2, 15), 300: (300, 150, 7.1, 10.7, 15), 330: (330, 160, 7.5, 11.5, 18),
    360: (360, 170, 8.0, 12.7, 18), 400: (400, 180, 8.6, 13.5, 21), 450: (450, 190, 9.4, 14.6, 21),
    500: (500, 200, 10.2, 16.0, 21), 550: (550, 210, 11.1, 17.2, 24), 600: (600, 220, 12.0, 19.0, 24),
}
HEA = {
    100: (96, 100, 5.0, 8.0, 12), 120: (114, 120, 5.0, 8.0, 12), 140: (133, 140, 5.5, 8.5, 12),
    160: (152, 160, 6.0, 9.0, 15), 180: (171, 180, 6.0, 9.5, 15), 200: (190, 200, 6.5, 10.0, 18),
    220: (210, 220, 7.0, 11.0, 18), 240: (230, 240, 7.5, 12.0, 21), 260: (250, 260, 7.5, 12.5, 24),
    280: (270, 280, 8.0, 13.0, 24), 300: (290, 300, 8.5, 14.0, 27), 320: (310, 300, 9.0, 15.5, 27),
    340: (330, 300, 9.5, 16.5, 27), 360: (350, 300, 10.0, 17.5, 27), 400: (390, 300, 11.0, 19.0, 27),
    450: (440, 300, 11.5, 21.0, 27), 500: (490, 300, 12.0, 23.0, 27), 550: (540, 300, 12.5, 24.0, 27),
    600: (590, 300, 13.0, 25.0, 27), 650: (640, 300, 13.5, 26.0, 27), 700: (690, 300, 14.5, 27.0, 27),
    800: (790, 300, 15.0, 28.0, 30), 900: (890, 300, 16.0, 30.0, 30), 1000: (990, 300, 16.5, 31.0, 30),
}
HEB = {
    100: (100, 100, 6.0, 10.0, 12), 120: (120, 120, 6.5, 11.0, 12), 140: (140, 140, 7.0, 12.0, 12),
    160: (160, 160, 8.0, 13.0, 15), 180: (180, 180, 8.5, 14.0, 15), 200: (200, 200, 9.0, 15.0, 18),
    220: (220, 220, 9.5, 16.0, 18), 240: (240, 240, 10.0, 17.0, 21), 260: (260, 260, 10.0, 17.5, 24),
    280: (280, 280, 10.5, 18.0, 24), 300: (300, 300, 11.0, 19.0, 27), 320: (320, 300, 11.5, 20.5, 27),
    340: (340, 300, 12.0, 21.5, 27), 360: (360, 300, 12.5, 22.5, 27), 400: (400, 300, 13.5, 24.0, 27),
    450: (450, 300, 14.0, 26.0, 27), 500: (500, 300, 14.5, 28.0, 27), 550: (550, 300, 15.0, 29.0, 27),
    600: (600, 300, 15.5, 30.0, 27), 650: (650, 300, 16.0, 31.0, 27), 700: (700, 300, 17.0, 32.0, 27),
    800: (800, 300, 17.5, 33.0, 30), 900: (900, 300, 18.5, 35.0, 30), 1000: (1000, 300, 19.0, 36.0, 30),
}
HEM = {
    100: (120, 106, 12.0, 20.0, 12), 120: (140, 126, 12.5, 21.0, 12), 140: (160, 146, 13.0, 22.0, 12),
    160: (180, 166, 14.0, 23.0, 15), 180: (200, 186, 14.5, 24.0, 15), 200: (220, 206, 15.0, 25.0, 18),
    220: (240, 226, 15.5, 26.0, 18), 240: (270, 248, 18.0, 32.0, 21), 260: (290, 268, 18.0, 32.5, 24),
    280: (310, 288, 18.5, 33.0, 24), 300: (340, 310, 21.0, 39.0, 27), 320: (359, 309, 21.0, 40.0, 27),
    340: (377, 309, 21.0, 40.0, 27), 360: (395, 308, 21.0, 40.0, 27), 400: (432, 307, 21.0, 40.0, 27),
    450: (478, 307, 21.0, 40.0, 27), 500: (524, 306, 21.0, 40.0, 27), 550: (572, 306, 21.0, 40.0, 27),
    600: (620, 305, 21.0, 40.0, 27), 650: (668, 305, 21.0, 40.0, 27), 700: (716, 304, 21.0, 40.0, 27),
    800: (814, 303, 21.0, 40.0, 30), 900: (910, 302, 21.0, 40.0, 30), 1000: (1008, 302, 21.0, 40.0, 30),
}
UNP = {
    80: (80, 45, 6.0, 8.0, 8), 100: (100, 50, 6.0, 8.5, 8.5), 120: (120, 55, 7.0, 9.0, 9),
    140: (140, 60, 7.0, 10.0, 10), 160: (160, 65, 7.5, 10.5, 10.5), 180: (180, 70, 8.0, 11.0, 11),
    200: (200, 75, 8.5, 11.5, 11.5), 220: (220, 80, 9.0, 12.5, 12.5), 240: (240, 85, 9.5, 13.0, 13),
    260: (260, 90, 10.0, 14.0, 14), 280: (280, 95, 10.0, 15.0, 15), 300: (300, 100, 10.0, 16.0, 16),
    320: (320, 100, 14.0, 17.5, 17.5), 350: (350, 100, 14.0, 16.0, 16), 380: (380, 102, 13.5, 16.0, 16),
    400: (400, 110, 14.0, 18.0, 18),
}

DIKTES = [2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 6.3, 8.0, 10.0, 12.0, 12.5, 14.2, 16.0, 20.0]
SHS_MATEN = [40, 50, 60, 70, 80, 90, 100, 120, 140, 150, 160, 180, 200, 220, 250, 260,
             300, 350, 400]
RHS_MATEN = [(50, 30), (60, 40), (80, 40), (80, 60), (100, 50), (100, 60), (120, 60),
             (120, 80), (140, 80), (150, 100), (160, 80), (180, 100), (200, 100),
             (200, 120), (250, 150), (300, 100), (300, 200), (350, 250), (400, 200),
             (450, 250), (500, 300)]
CHS_MATEN = [33.7, 42.4, 48.3, 60.3, 76.1, 88.9, 101.6, 114.3, 139.7, 168.3, 193.7,
             219.1, 244.5, 273.0, 323.9, 355.6, 406.4, 457.0, 508.0]
CHS_DIKTES = [2.6, 3.2, 4.0, 5.0, 6.3, 8.0, 10.0, 12.5, 16.0]


def _dikte_ok(maat, t):
    return 8 <= maat / t <= 50 and t <= 20


def _fmt(x):
    return ("%g" % x)


# ------------------------------------------------------------- typenlijst
TYPES = {
    "IPE": "IPE-profiel (warmgewalst)",
    "HEA": "HEA-profiel (warmgewalst)",
    "HEB": "HEB-profiel (warmgewalst)",
    "HEM": "HEM-profiel (warmgewalst)",
    "UNP": "UNP-profiel (tapse flens, gemiddelde dikte)",
    "SHS_warm": "Koker vierkant warmgevormd EN 10210",
    "SHS_koud": "Koker vierkant koudgevormd EN 10219",
    "RHS_warm": "Koker rechthoekig warmgevormd EN 10210",
    "RHS_koud": "Koker rechthoekig koudgevormd EN 10219",
    "CHS": "Buis rond EN 10210",
    "Plaat": "Plaat / strip (b x t)",
    "Eigen_I": "Gelast I-profiel (h, b, tw, tf)",
    "Eigen_koker": "Gelaste koker uit platen (h, b, t)",
}
ORIENTATIES = ["Staand", "Liggend", "Open rechts", "Open links", "Open boven", "Open onder",
               "Horizontaal", "Verticaal"]


def profiel_lijst(type_):
    if type_ in ("IPE", "HEA", "HEB", "HEM", "UNP"):
        return ["%s %d" % (type_, k) for k in globals()[type_]]
    if type_.startswith("SHS"):
        return ["SHS %dx%s" % (b, _fmt(t)) for b in SHS_MATEN for t in DIKTES if _dikte_ok(b, t)]
    if type_.startswith("RHS"):
        return ["RHS %dx%dx%s" % (h, b, _fmt(t)) for h, b in RHS_MATEN for t in DIKTES
                if _dikte_ok(h, t) and b / t >= 5]
    if type_ == "CHS":
        return ["CHS %sx%s" % (_fmt(d), _fmt(t)) for d in CHS_MATEN for t in CHS_DIKTES
                if 10 <= d / t <= 60]
    return []


# ---------------------------------------------------------------- vormklasse
class Vorm:
    """Losse doorsnede (in lokale coordinaten, bbox-centrum in de oorsprong)."""

    def __init__(self, naam, polys, elementen, Av, It, gesloten, tmax, afm, is_plaat=False):
        self.naam = naam
        self.polys = polys          # [(teken, punten)]
        self.elementen = elementen  # plaatvelden voor classificatie
        self.Av = Av                # afschuifoppervlak voor verticale dwarskracht
        self.It = It
        self.gesloten = gesloten
        self.tmax = tmax
        self.afm = afm
        self.is_plaat = is_plaat
        self.centreer()

    def centreer(self):
        y0, y1, z0, z1 = g.bbox(self.polys)
        self.transform(lambda p: (p[0] - (y0 + y1) / 2, p[1] - (z0 + z1) / 2))

    def transform(self, f, spiegelt=False):
        nieuw = []
        for teken, pts in self.polys:
            p2 = [f(p) for p in pts]
            if spiegelt:
                p2.reverse()
            nieuw.append((teken, p2))
        self.polys = nieuw
        for el in self.elementen:
            el["p1"], el["p2"] = f(el["p1"]), f(el["p2"])


def _el(naam, soort, c, t, p1, p2):
    return {"naam": naam, "soort": soort, "c": c, "t": t, "p1": p1, "p2": p2}


def _It_open(rechthoeken):
    """St. Venant torsie voor open dunwandige delen: sum b t^3 (1/3 - 0.21 t/b ...)."""
    It = 0.0
    for b, t in rechthoeken:
        b, t = max(b, t), min(b, t)
        It += b * t ** 3 * (1 / 3 - 0.21 * t / b * (1 - t ** 4 / (12 * b ** 4)))
    return It


# ------------------------------------------------------------- vormfabrieken
def _i_vorm(naam, h, b, tw, tf, r, gewalst=True):
    yb, zb = b / 2, h / 2
    pts = [(-yb, -zb), (yb, -zb), (yb, -zb + tf)]
    if r > 0:
        pts += boog_lijst(tw / 2 + r, -zb + tf + r, r, 270, 180)
    else:
        pts += [(tw / 2, -zb + tf)]
    if r > 0:
        pts += boog_lijst(tw / 2 + r, zb - tf - r, r, 180, 90)
    else:
        pts += [(tw / 2, zb - tf)]
    pts += [(yb, zb - tf), (yb, zb), (-yb, zb), (-yb, zb - tf)]
    if r > 0:
        pts += boog_lijst(-tw / 2 - r, zb - tf - r, r, 90, 0)
        pts += boog_lijst(-tw / 2 - r, -zb + tf + r, r, 0, -90)
    else:
        pts += [(-tw / 2, zb - tf), (-tw / 2, -zb + tf)]
    pts += [(-yb, -zb + tf)]
    cw = h - 2 * tf - 2 * r
    cf = (b - tw - 2 * r) / 2
    els = [_el("lijf", "intern", cw, tw, (0, -cw / 2), (0, cw / 2))]
    for zf, nm in ((zb - tf / 2, "bovenflens"), (-zb + tf / 2, "onderflens")):
        els.append(_el(nm + " rechts", "uitstekend", cf, tf, (tw / 2 + r, zf), (yb, zf)))
        els.append(_el(nm + " links", "uitstekend", cf, tf, (-yb, zf), (-tw / 2 - r, zf)))
    A = g.som_integralen([(1, pts)])[0]
    hw = h - 2 * tf
    Av = max(A - 2 * b * tf + (tw + 2 * r) * tf, hw * tw) if gewalst else hw * tw
    Av_lig = A - hw * tw
    if gewalst and r > 0:
        # warmgewalst I-profiel incl. afrondingen (o.a. ArcelorMittal / SCI P363)
        D = ((tf + r) ** 2 + tw * (r + tw / 4)) / (2 * r + tf)
        It = (2 / 3 * (b - 0.63 * tf) * tf ** 3 + (h - 2 * tf) * tw ** 3 / 3
              + 2 * (tw / tf) * (0.145 + 0.1 * r / tf) * D ** 4)
    else:
        It = _It_open([(b, tf), (b, tf), (hw, tw)])
    v = Vorm(naam, [(1, pts)], els, Av, It, False, max(tw, tf),
             {"h": h, "b": b, "tw": tw, "tf": tf, "r": r})
    v.Av_lig = Av_lig
    return v


def boog_lijst(cy, cz, r, a0, a1, n=8):
    return g.boog(cy, cz, r, a0, a1, n)


def _unp_vorm(naam, h, b, tw, tf, r):
    yb, zb = b / 2, h / 2
    pts = [(-yb, -zb), (yb, -zb), (yb, -zb + tf), (-yb + tw, -zb + tf),
           (-yb + tw, zb - tf), (yb, zb - tf), (yb, zb), (-yb, zb)]
    cw = h - 2 * tf - 2 * r
    cf = b - tw - r
    els = [_el("lijf", "intern", cw, tw, (-yb + tw / 2, -cw / 2), (-yb + tw / 2, cw / 2)),
           _el("bovenflens", "uitstekend", cf, tf, (-yb + tw + r, zb - tf / 2), (yb, zb - tf / 2)),
           _el("onderflens", "uitstekend", cf, tf, (-yb + tw + r, -zb + tf / 2), (yb, -zb + tf / 2))]
    A = g.som_integralen([(1, pts)])[0]
    Av = A - 2 * b * tf + (tw + r) * tf
    v = Vorm(naam, [(1, pts)], els, Av, _It_open([(b, tf), (b, tf), (h - 2 * tf, tw)]), False,
             max(tw, tf), {"h": h, "b": b, "tw": tw, "tf": tf, "r": r})
    v.Av_lig = A - (h - 2 * tf) * tw
    return v


def _koker_vorm(naam, h, b, t, ro, ri, c_aftrek):
    buiten = g.afgeronde_rechthoek(b, h, ro)
    binnen = g.afgeronde_rechthoek(b - 2 * t, h - 2 * t, ri)
    polys = [(1, buiten), (-1, binnen)]
    A = g.som_integralen(polys)[0]
    ch, cb = h - c_aftrek * t, b - c_aftrek * t
    els = [_el("bovenwand", "intern", cb, t, (-cb / 2, h / 2 - t / 2), (cb / 2, h / 2 - t / 2)),
           _el("onderwand", "intern", cb, t, (-cb / 2, -h / 2 + t / 2), (cb / 2, -h / 2 + t / 2)),
           _el("lijf links", "intern", ch, t, (-b / 2 + t / 2, -ch / 2), (-b / 2 + t / 2, ch / 2)),
           _el("lijf rechts", "intern", ch, t, (b / 2 - t / 2, -ch / 2), (b / 2 - t / 2, ch / 2))]
    # torsie gesloten doorsnede (EN 10219-2 bijlage)
    rm = (ro + ri) / 2
    p = 2 * ((b - t) + (h - t)) - 2 * rm * (4 - math.pi)
    Am = (b - t) * (h - t) - rm ** 2 * (4 - math.pi)
    K = 2 * t * Am / p
    It = t ** 3 * p / 3 + 2 * K * Am
    v = Vorm(naam, polys, els, A * h / (b + h), It, True, t,
             {"h": h, "b": b, "t": t, "ro": ro, "ri": ri})
    v.Av_lig = A * b / (b + h)
    return v


def hoekstralen(t, soort):
    if soort == "warm":
        return 1.5 * t, 1.0 * t
    ro = 2.0 * t if t <= 6 else (2.5 * t if t <= 10 else 3.0 * t)
    return ro, ro - t


def _chs_vorm(naam, d, t):
    polys = [(1, g.cirkel(d)), (-1, g.cirkel(d - 2 * t))]
    A = g.som_integralen(polys)[0]
    It = math.pi / 32 * (d ** 4 - (d - 2 * t) ** 4)
    els = [_el("buiswand", "buis", d, t, (0, -d / 2), (0, d / 2))]
    v = Vorm(naam, polys, els, 2 * A / math.pi, It, True, t, {"d": d, "t": t})
    v.Av_lig = v.Av
    return v


def _plaat_vorm(naam, b, t):
    polys = [(1, g.rechthoek(b, t))]
    v = Vorm(naam, polys, [], 0.0, _It_open([(b, t)]), False, t, {"b": b, "t": t},
             is_plaat=True)
    v.Av_lig = b * t
    return v


# ------------------------------------------------------------------ hoofd
def maak_vorm(type_, profiel=None, b=None, h=None, t=None, tf=None, orientatie="Staand"):
    """Bouw een Vorm uit een type + profielnaam of eigen maten."""
    orientatie = (orientatie or "").strip() or "Staand"
    if type_ in ("IPE", "HEA", "HEB", "HEM"):
        nr = int(str(profiel).split()[-1])
        hh, bb, tw, tff, r = globals()[type_][nr]
        v = _i_vorm(profiel, hh, bb, tw, tff, r)
    elif type_ == "UNP":
        nr = int(str(profiel).split()[-1])
        v = _unp_vorm(profiel, *UNP[nr])
    elif type_ in ("SHS_warm", "SHS_koud", "RHS_warm", "RHS_koud"):
        maten = [float(x) for x in str(profiel).split()[1].split("x")]
        if type_.startswith("SHS"):
            hh = bb = maten[0]
            tt = maten[1]
        else:
            hh, bb, tt = maten
        ro, ri = hoekstralen(tt, type_.split("_")[1])
        v = _koker_vorm(profiel, hh, bb, tt, ro, ri, 3.0)
    elif type_ == "CHS":
        d, tt = [float(x) for x in str(profiel).split()[1].split("x")]
        v = _chs_vorm(profiel, d, tt)
    elif type_ == "Plaat":
        v = _plaat_vorm("PL %gx%g" % (b, t), float(b), float(t))
    elif type_ == "Eigen_I":
        v = _i_vorm("Gelast I %gx%gx%gx%g" % (h, b, t, tf), float(h), float(b), float(t),
                    float(tf), 0.0, gewalst=False)
    elif type_ == "Eigen_koker":
        v = _koker_vorm("Gelaste koker %gx%gx%g" % (h, b, t), float(h), float(b), float(t),
                        0.0, 0.0, 2.0)
        v.gesloten = True
        v.Av = 2 * (float(h) - 2 * float(t)) * float(t)
        v.Av_lig = 2 * (float(b) - 2 * float(t)) * float(t)
    else:
        raise ValueError("Onbekend type: %s" % type_)

    # ---- orientatie
    o = orientatie.lower()
    if type_ == "Plaat":
        if o.startswith("vert"):
            v.transform(g.draai_ccw)
            v.Av = v.Av_lig
    elif type_ == "UNP":
        if o == "open links":
            v.transform(g.spiegel_y, spiegelt=True)
        elif o == "open boven":
            v.transform(g.draai_ccw)
            v.Av = v.Av_lig
        elif o == "open onder":
            v.transform(g.draai_cw)
            v.Av = v.Av_lig
    elif type_ != "CHS":
        if o.startswith("lig"):
            v.transform(g.draai_ccw)
            v.Av = v.Av_lig
    v.centreer()
    v.orientatie = orientatie
    return v


def profiel_maten(type_, profiel):
    """(h, b, tw/t, tf, r) voor in de profieltabel."""
    if type_ in ("IPE", "HEA", "HEB", "HEM", "UNP"):
        return globals()[type_][int(profiel.split()[-1])]
    maten = [float(x) for x in profiel.split()[1].split("x")]
    if type_.startswith("SHS"):
        ro, _ = hoekstralen(maten[1], type_.split("_")[1])
        return (maten[0], maten[0], maten[1], None, ro)
    if type_.startswith("RHS"):
        ro, _ = hoekstralen(maten[2], type_.split("_")[1])
        return (maten[0], maten[1], maten[2], None, ro)
    return (maten[0], maten[0], maten[1], None, None)
