"""
Samengestelde doorsnede: plaatsen van onderdelen, eigenschappen,
classificatie (NEN-EN 1993-1-1 tabel 5.2) en kip-grootheden.
"""
import math
import geometrie as g
import normen as nm
from profielen import maak_vorm

TOL = 0.01  # mm, contacttolerantie


class Onderdeel:
    def __init__(self, nr, rij, vorm):
        self.nr = nr
        self.rij = rij               # ruwe invoer (dict)
        self.vorm = vorm
        self.staal = rij.get("staal", "S355")
        self.fy, self.fu = nm.sterkte(self.staal, vorm.tmax)
        self.eps = nm.epsilon(self.fy)
        self.polys = vorm.polys
        self.elementen = [dict(e) for e in vorm.elementen]

    def plaats(self, dy, dz):
        self.polys = [(t, g.verschuif(p, dy, dz)) for t, p in self.polys]
        for e in self.elementen:
            e["p1"] = (e["p1"][0] + dy, e["p1"][1] + dz)
            e["p2"] = (e["p2"][0] + dy, e["p2"][1] + dz)

    @property
    def bbox(self):
        return g.bbox(self.polys)

    @property
    def A(self):
        return g.som_integralen(self.polys)[0]


# ---------------------------------------------------------------- plaatsing
def bouw_doorsnede(rijen):
    """rijen: lijst dicts met type, profiel, b, h, t, tf, orientatie, plaatsing,
    ref, dy, dz, staal, las_a, las_n. Geeft (onderdelen, meldingen)."""
    meldingen = []
    delen = []
    z_stapel = 0.0
    eerste_stapel = True
    for i, r in enumerate(rijen, start=1):
        v = maak_vorm(r["type"], r.get("profiel"), r.get("b"), r.get("h"), r.get("t"),
                      r.get("tf"), r.get("orientatie"))
        d = Onderdeel(int(float(r.get("nr") or i)), r, v)
        y0, y1, z0, z1 = d.bbox
        hoogte = z1 - z0
        breedte = y1 - y0
        pl = (r.get("plaatsing") or "Stapel").strip()
        dy, dz = float(r.get("dy") or 0), float(r.get("dz") or 0)
        ref = None
        if pl not in ("Stapel", "Handmatig"):
            try:
                ref = delen[int(r.get("ref")) - 1]
            except (TypeError, ValueError, IndexError):
                raise ValueError("Onderdeel %d: geldig 'Ref.nr' (eerder onderdeel) vereist "
                                 "voor plaatsing '%s'" % (i, pl))
            ry0, ry1, rz0, rz1 = ref.bbox
        if pl == "Stapel":
            if eerste_stapel:
                z_stapel = 0.0
                eerste_stapel = False
            d.plaats(dy, z_stapel - hoogte / 2 + dz)
            z_stapel = z_stapel - hoogte + dz
        elif pl == "Onder":
            d.plaats((ry0 + ry1) / 2 + dy, rz0 - hoogte / 2 + dz)
        elif pl == "Boven op":
            d.plaats((ry0 + ry1) / 2 + dy, rz1 + hoogte / 2 + dz)
        elif pl == "Links tegen":
            d.plaats(ry0 - breedte / 2 + dy, (rz0 + rz1) / 2 + dz)
        elif pl == "Rechts tegen":
            d.plaats(ry1 + breedte / 2 + dy, (rz0 + rz1) / 2 + dz)
        elif pl == "Handmatig":
            d.plaats(dy, dz)
        else:
            raise ValueError("Onbekende plaatsing '%s' bij onderdeel %d" % (pl, i))
        delen.append(d)

    # Verschuif zodat z = 0 aan de onderzijde ligt, y = 0 in het midden.
    y0 = min(d.bbox[0] for d in delen)
    y1 = max(d.bbox[1] for d in delen)
    zmin = min(d.bbox[2] for d in delen)
    for d in delen:
        d.plaats(-(y0 + y1) / 2, -zmin)

    # overlapcontrole
    for i, a in enumerate(delen):
        for b in delen[i + 1:]:
            if _overlap(a, b):
                meldingen.append("Let op: onderdeel %d en %d overlappen elkaar." % (a.nr, b.nr))
    # contact (anders is het geen samengestelde doorsnede)
    for d in delen[1:]:
        if not any(_contacten(d, e) for e in delen if e is not d):
            meldingen.append("Let op: onderdeel %d raakt geen ander onderdeel "
                             "(geen lasverbinding mogelijk)." % d.nr)
    for d in delen:
        if d.vorm.is_plaat:
            d.elementen = _plaat_elementen(d, delen, meldingen)
    return delen, meldingen


def _overlap(a, b, n=30):
    ay0, ay1, az0, az1 = a.bbox
    by0, by1, bz0, bz1 = b.bbox
    y0, y1 = max(ay0, by0), min(ay1, by1)
    z0, z1 = max(az0, bz0), min(az1, bz1)
    if y1 - y0 < 0.5 or z1 - z0 < 0.5:
        return False
    for i in range(n):
        for j in range(n):
            p = (y0 + (i + 0.5) * (y1 - y0) / n, z0 + (j + 0.5) * (z1 - z0) / n)
            if g.punt_in_polys(p, a.polys) and g.punt_in_polys(p, b.polys):
                return True
    return False


def _contacten(a, b):
    """Collineaire, overlappende randen tussen twee onderdelen.
    Geeft lijst (richting 'h'/'v', coordinaat, van, tot)."""
    uit = []
    rb = g.randen(b.polys)
    for p, q in g.randen(a.polys):
        if abs(p[1] - q[1]) < TOL:      # horizontale rand
            lo, hi = sorted((p[0], q[0]))
            for s, t in rb:
                if abs(s[1] - t[1]) < TOL and abs(s[1] - p[1]) < TOL:
                    l2, h2 = sorted((s[0], t[0]))
                    a0, a1 = max(lo, l2), min(hi, h2)
                    if a1 - a0 > TOL:
                        uit.append(("h", p[1], a0, a1))
        elif abs(p[0] - q[0]) < TOL:    # verticale rand
            lo, hi = sorted((p[1], q[1]))
            for s, t in rb:
                if abs(s[0] - t[0]) < TOL and abs(s[0] - p[0]) < TOL:
                    l2, h2 = sorted((s[1], t[1]))
                    a0, a1 = max(lo, l2), min(hi, h2)
                    if a1 - a0 > TOL:
                        uit.append(("v", p[0], a0, a1))
    return uit


def _plaat_elementen(d, delen, meldingen):
    """Bepaal steunpunten van een plaat via contactlijnen met andere onderdelen
    en deel de plaat op in interne en uitstekende delen (tabel 5.2)."""
    y0, y1, z0, z1 = d.bbox
    horizontaal = (y1 - y0) >= (z1 - z0)
    t = (z1 - z0) if horizontaal else (y1 - y0)
    lo, hi = (y0, y1) if horizontaal else (z0, z1)
    steun = set()
    for e in delen:
        if e is d:
            continue
        for rich, coord, a0, a1 in _contacten(d, e):
            if horizontaal:
                if rich == "h":                     # vlak contact boven/onder
                    steun.update((a0, a1))
                elif rich == "v":                   # kopse kant ondersteund
                    steun.add(coord)
            else:
                if rich == "v":
                    steun.update((a0, a1))
                elif rich == "h":
                    steun.add(coord)
    pts = sorted(s for s in steun if lo - TOL <= s <= hi + TOL)
    # ontdubbelen
    s2 = []
    for s in pts:
        if not s2 or s - s2[-1] > TOL:
            s2.append(s)
    els = []
    mid = (z0 + z1) / 2 if horizontaal else (y0 + y1) / 2

    def seg(naam, soort, a, b):
        if b - a <= TOL:
            return
        if horizontaal:
            els.append({"naam": naam, "soort": soort, "c": b - a, "t": t,
                        "p1": (a, mid), "p2": (b, mid)})
        else:
            els.append({"naam": naam, "soort": soort, "c": b - a, "t": t,
                        "p1": (mid, a), "p2": (mid, b)})

    if not s2:
        meldingen.append("Let op: plaat %d heeft geen steunlijnen; beschouwd als vrij "
                         "uitstekend deel." % d.nr)
        seg("plaat (vrij)", "uitstekend", lo, hi)
        return els
    seg("plaat uitstekend " + ("links" if horizontaal else "onder"), "uitstekend", lo, s2[0])
    for a, b in zip(s2[:-1], s2[1:]):
        seg("plaat intern", "intern", a, b)
    seg("plaat uitstekend " + ("rechts" if horizontaal else "boven"), "uitstekend", s2[-1], hi)
    return els


# ----------------------------------------------------------- eigenschappen
def eigenschappen(delen):
    res = {}
    A = Qy = Qz = Jyy = Jzz = Jyz = 0.0
    for d in delen:
        a, qy, qz, jyy, jzz, jyz = g.som_integralen(d.polys)
        d.A_ = a
        d.zc_ = qz / a
        d.yc_ = qy / a
        A += a; Qy += qy; Qz += qz; Jyy += jyy; Jzz += jzz; Jyz += jyz
    yc, zc = Qy / A, Qz / A
    Iy = Jzz - A * zc ** 2
    Iz = Jyy - A * yc ** 2
    Iyz = Jyz - A * yc * zc
    ymin = min(d.bbox[0] for d in delen); ymax = max(d.bbox[1] for d in delen)
    zmin = min(d.bbox[2] for d in delen); zmax = max(d.bbox[3] for d in delen)
    res.update(A=A, yc=yc, zel=zc, Iy=Iy, Iz=Iz, Iyz=Iyz, h=zmax - zmin, b=ymax - ymin,
               zmin=zmin, zmax=zmax, ymin=ymin, ymax=ymax)
    res["Wel_boven"] = Iy / (zmax - zc)
    res["Wel_onder"] = Iy / (zc - zmin)
    res["Wel_z"] = Iz / max(ymax - yc, yc - ymin)
    res["massa"] = A * 1e-6 * 7850.0          # kg/m
    res["eigengewicht"] = A * nm.GAMMA_STAAL * 1e-6  # kN/m (= N/mm)

    # elastisch moment (mogelijk gemengde staalsoorten)
    Mel = min(d.fy * Iy / max(d.bbox[3] - zc, zc - d.bbox[2]) for d in delen)
    res["Mel"] = Mel  # Nmm, zonder gamma
    fy_ref = min(d.fy for d in delen)
    res["fy_ref"] = fy_ref

    # plastische neutrale lijn (krachtenevenwicht met fy per onderdeel)
    zp, Mpl = _plastisch(delen, "z", zmin, zmax)
    res["zpl"], res["Mpl"] = zp, Mpl
    res["Wpl"] = Mpl / fy_ref
    yp, Mplz = _plastisch(delen, "y", ymin, ymax)
    res["Wpl_z"] = Mplz / fy_ref

    # afschuifoppervlak (verticale dwarskracht)
    res["Vpl_kracht"] = sum(d.vorm.Av * d.fy / math.sqrt(3) for d in delen)  # N zonder gamma
    res["Av"] = sum(d.vorm.Av for d in delen)

    # torsie / welving / kipgrootheden
    res["It"] = sum(d.vorm.It for d in delen)
    res["gesloten"] = any(d.vorm.gesloten for d in delen)
    res.update(_kip_grootheden(delen, res))
    res["gewalst_enkel"] = (len(delen) == 1 and
                            delen[0].rij.get("type") in ("IPE", "HEA", "HEB", "HEM", "UNP"))
    res["symmetrisch"] =abs(yc) < 0.5 and abs(Iyz) < 1e-3 * max(Iy, 1)
    return res


def _plastisch(delen, as_, lo, hi):
    def kracht(c):
        f = 0.0
        for d in delen:
            ab = g.som_integralen(g.clip_polys(d.polys, as_, c, True))[0]
            ao = g.som_integralen(g.clip_polys(d.polys, as_, c, False))[0]
            f += d.fy * (ab - ao)
        return f
    a, b = lo, hi
    for _ in range(80):
        m = (a + b) / 2
        if kracht(m) > 0:
            a = m
        else:
            b = m
    c = (a + b) / 2
    k = 2 if as_ == "z" else 1
    M = 0.0
    for d in delen:
        ib = g.som_integralen(g.clip_polys(d.polys, as_, c, True))
        io = g.som_integralen(g.clip_polys(d.polys, as_, c, False))
        M += d.fy * ((ib[k] - c * ib[0]) - (io[k] - c * io[0]))
    return c, M


def _alle_polys(delen):
    return [p for d in delen for p in d.polys]


def _iz_deel(polys, z_lo, z_hi, yc, n=60):
    """Iz (om y = yc) van het deel tussen z_lo en z_hi en het 'Iz-zwaartepunt'
    (int y^2 z dA / int y^2 dA) -> positie van de flens voor kip."""
    Iz = Iz_z = 0.0
    dz = (z_hi - z_lo) / n
    for i in range(n):
        s = g.strook(polys, z_lo + i * dz, z_lo + (i + 1) * dz)
        if not s:
            continue
        A, Qy, Qz, Jyy, _, _ = g.som_integralen(s)
        if A <= 0:
            continue
        iz = Jyy - 2 * yc * Qy + yc ** 2 * A
        Iz += iz
        Iz_z += iz * Qz / A
    return Iz, (Iz_z / Iz if Iz > 0 else (z_lo + z_hi) / 2)


def _kip_grootheden(delen, r):
    polys = _alle_polys(delen)
    I_b, zf_b = _iz_deel(polys, r["zel"], r["zmax"], r["yc"])
    I_o, zf_o = _iz_deel(polys, r["zmin"], r["zel"], r["yc"])
    hs = zf_b - zf_o
    zs = zf_b - hs * I_o / (I_b + I_o)        # dwarskrachtcentrum
    Iw = 0.0 if r["gesloten"] else I_b * I_o / (I_b + I_o) * hs ** 2
    return {"Iz_boven": I_b, "Iz_onder": I_o, "hs": hs, "zs": zs, "Iw": Iw}


# ------------------------------------------------------------ classificatie
def classificeer(delen, eig, teken):
    """teken = +1: positief moment (druk boven), -1: negatief moment (druk onder).
    Geeft (klasse, rijen) volgens NEN-EN 1993-1-1 tabel 5.2."""
    zel, zpl = eig["zel"], eig["zpl"]
    rijen = []
    klasse = 1
    for d in delen:
        eps = d.eps
        for el in d.elementen:
            c, t = el["c"], el["t"]
            ct = c / t
            z1, z2 = sorted((el["p1"][1], el["p2"][1]))
            horiz = abs(z2 - z1) < 1e-6
            druk_pl = max(teken * (z1 - zpl), teken * (z2 - zpl)) > 1e-6
            druk_el = max(teken * (z1 - zel), teken * (z2 - zel)) > 1e-6
            opm = ""
            if el["soort"] == "buis":
                lim = [50 * eps ** 2, 70 * eps ** 2, 90 * eps ** 2]
                opm = "buis d/t"
                if not druk_el and not druk_pl:
                    lim = [math.inf] * 3
            elif horiz or el["soort"] == "uitstekend":
                if el["soort"] == "intern":
                    lim = [33 * eps, 38 * eps, 42 * eps]
                    opm = "intern, druk"
                else:
                    lim = [9 * eps, 10 * eps, 14 * eps]
                    opm = "uitstekend, druk"
                if not horiz:
                    opm += " (conservatief: volledig druk)"
                if not druk_pl:
                    lim[0] = lim[1] = math.inf
                if not druk_el:
                    lim[2] = math.inf
                if not druk_pl and not druk_el:
                    opm = "trek"
            else:  # verticaal intern deel: buiging (lijf)
                if teken > 0:
                    lc = min(max(z2 - zpl, 0), c)
                    s1, s2 = z2 - zel, z1 - zel
                else:
                    lc = min(max(zpl - z1, 0), c)
                    s1, s2 = zel - z1, zel - z2
                alpha = lc / c
                if alpha <= 1e-9:
                    l1 = l2 = math.inf
                elif alpha > 0.5:
                    l1 = 396 * eps / (13 * alpha - 1)
                    l2 = 456 * eps / (13 * alpha - 1)
                else:
                    l1 = 36 * eps / alpha
                    l2 = 41.5 * eps / alpha
                if s1 <= 0:
                    l3 = math.inf
                    psi = None
                else:
                    psi = s2 / s1
                    l3 = 42 * eps / (0.67 + 0.33 * psi) if psi > -1 else \
                        62 * eps * (1 - psi) * math.sqrt(-psi)
                lim = [l1, l2, l3]
                opm = "lijf, alpha=%.2f%s" % (alpha, "" if psi is None else ", psi=%.2f" % psi)
            if ct <= lim[0]:
                k = 1
            elif ct <= lim[1]:
                k = 2
            elif ct <= lim[2]:
                k = 3
            else:
                k = 4
            klasse = max(klasse, k)
            rijen.append({"onderdeel": d.nr, "element": el["naam"], "c": c, "t": t, "ct": ct,
                          "eps": eps, "lim1": lim[0], "lim2": lim[1], "lim3": lim[2],
                          "klasse": k, "opm": opm})
    return klasse, rijen


def schuifstroom_S(delen, eig, deel, richting, coord):
    """Statisch moment S voor de las-schuifstroom v = V S / Iy."""
    zel = eig["zel"]
    if richting == "h":
        onder = g.clip_polys(_alle_polys(delen), "z", coord, False)
        A, _, Qz, *_ = g.som_integralen(onder)
        return abs(Qz - zel * A)
    # verticale aansluiting: grootste halve statisch moment van het aangesloten deel
    s = []
    for boven in (True, False):
        A, _, Qz, *_ = g.som_integralen(g.clip_polys(deel.polys, "z", zel, boven))
        s.append(abs(Qz - zel * A))
    return max(s)


def webben(delen):
    """Verticale interne elementen (lijfplooi-controle en M-V interactie)."""
    uit = []
    for d in delen:
        for el in d.elementen:
            if abs(el["p1"][0] - el["p2"][0]) < 1e-6 and el["soort"] == "intern":
                uit.append((d, el))
    return uit


contacten = _contacten
