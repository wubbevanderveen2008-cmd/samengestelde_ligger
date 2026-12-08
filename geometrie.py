"""
Geometrie-kern: polygonen, oppervlakte-integralen en clippen.

Assenstelsel (conform NEN-EN 1993-1-1):
    y = horizontaal (breedte), z = verticaal (hoogte, positief omhoog).
    Iy = integraal z^2 dA  -> buiging om de sterke (horizontale) as.
Alle maten in mm.
"""
import math

TOL = 1e-6


# ---------------------------------------------------------------- polygonen
def boog(cy, cz, r, a0, a1, n=12):
    """Punten op een cirkelboog (hoeken in graden), inclusief eindpunten."""
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def rechthoek(b, h, cy=0.0, cz=0.0):
    """Rechthoek (tegen de klok in), centrum (cy, cz)."""
    return [(cy - b / 2, cz - h / 2), (cy + b / 2, cz - h / 2),
            (cy + b / 2, cz + h / 2), (cy - b / 2, cz + h / 2)]


def afgeronde_rechthoek(b, h, r, n=12):
    """Rechthoek b x h met hoekstraal r, centrum in de oorsprong (CCW)."""
    if r <= TOL:
        return rechthoek(b, h)
    r = min(r, b / 2, h / 2)
    y, z = b / 2 - r, h / 2 - r
    pts = []
    pts += boog(y, -z, r, 270, 360, n)
    pts += boog(y, z, r, 0, 90, n)
    pts += boog(-y, z, r, 90, 180, n)
    pts += boog(-y, -z, r, 180, 270, n)
    return pts


def cirkel(d, n=240):
    r = d / 2
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


# ---------------------------------------------------------- transformaties
def transformeer(pts, functie):
    return [functie(p) for p in pts]


def draai_ccw(p):      # 90 graden tegen de klok in
    return (-p[1], p[0])


def draai_cw(p):       # 90 graden met de klok mee
    return (p[1], -p[0])


def spiegel_y(p):      # spiegelen in de verticale as
    return (-p[0], p[1])


def verschuif(pts, dy, dz):
    return [(p[0] + dy, p[1] + dz) for p in pts]


# ----------------------------------------------------- integralen (Green)
def integralen(pts):
    """Oppervlakte-integralen van een (CCW) polygoon.

    Geeft (A, Qy, Qz, Jyy, Jzz, Jyz) met
        A   = int dA
        Qy  = int y dA        Qz  = int z dA
        Jyy = int y^2 dA      Jzz = int z^2 dA      Jyz = int y z dA
    """
    A = Qy = Qz = Jyy = Jzz = Jyz = 0.0
    n = len(pts)
    if n < 3:
        return (0.0,) * 6
    for i in range(n):
        y0, z0 = pts[i]
        y1, z1 = pts[(i + 1) % n]
        c = y0 * z1 - y1 * z0
        A += c
        Qy += (y0 + y1) * c
        Qz += (z0 + z1) * c
        Jyy += (y0 * y0 + y0 * y1 + y1 * y1) * c
        Jzz += (z0 * z0 + z0 * z1 + z1 * z1) * c
        Jyz += (y0 * z1 + 2 * y0 * z0 + 2 * y1 * z1 + y1 * z0) * c
    return (A / 2, Qy / 6, Qz / 6, Jyy / 12, Jzz / 12, Jyz / 24)


def som_integralen(polys):
    """polys = lijst van (teken, punten). Gaten hebben teken -1."""
    tot = [0.0] * 6
    for teken, pts in polys:
        for k, v in enumerate(integralen(pts)):
            tot[k] += teken * v
    return tuple(tot)


# ------------------------------------------------------------------ clippen
def clip(pts, as_, c, boven):
    """Sutherland-Hodgman clip met een halfvlak.

    as_ = 'z' (horizontale lijn z=c) of 'y' (verticale lijn y=c);
    boven=True behoudt het deel met coordinaat >= c.
    Ook geldig voor concave polygonen wat betreft de integralen.
    """
    k = 1 if as_ == "z" else 0

    def binnen(p):
        return p[k] >= c if boven else p[k] <= c

    uit = []
    n = len(pts)
    for i in range(n):
        P, Q = pts[i], pts[(i + 1) % n]
        pin, qin = binnen(P), binnen(Q)
        if pin:
            uit.append(P)
        if pin != qin:
            t = (c - P[k]) / (Q[k] - P[k])
            uit.append((P[0] + t * (Q[0] - P[0]), P[1] + t * (Q[1] - P[1])))
    return uit


def clip_polys(polys, as_, c, boven):
    uit = []
    for teken, pts in polys:
        cp = clip(pts, as_, c, boven)
        if len(cp) >= 3:
            uit.append((teken, cp))
    return uit


def strook(polys, z_onder, z_boven):
    """Deel van de doorsnede tussen twee horizontale lijnen."""
    return clip_polys(clip_polys(polys, "z", z_onder, True), "z", z_boven, False)


# ---------------------------------------------------------- punt-in-vlak
def punt_in_polygoon(p, pts):
    y, z = p
    binnen = False
    n = len(pts)
    for i in range(n):
        y0, z0 = pts[i]
        y1, z1 = pts[(i + 1) % n]
        if (z0 > z) != (z1 > z):
            yk = y0 + (z - z0) * (y1 - y0) / (z1 - z0)
            if yk > y:
                binnen = not binnen
    return binnen


def punt_in_polys(p, polys):
    s = 0
    for teken, pts in polys:
        if punt_in_polygoon(p, pts):
            s += teken
    return s > 0


def bbox(polys):
    ys = [p[0] for _, pts in polys for p in pts]
    zs = [p[1] for _, pts in polys for p in pts]
    return min(ys), max(ys), min(zs), max(zs)


def randen(polys):
    """Alle randsegmenten (p, q) van de polygonen."""
    uit = []
    for _, pts in polys:
        n = len(pts)
        for i in range(n):
            uit.append((pts[i], pts[(i + 1) % n]))
    return uit
