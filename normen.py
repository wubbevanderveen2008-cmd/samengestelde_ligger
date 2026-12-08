"""
Normwaarden: NEN-EN 1990 + NB, NEN-EN 1991-1-1 + NB, NEN-EN 1993-1-1 + NB, NEN-EN 1993-1-8 + NB.
Alle waarden staan hier centraal zodat je ze kunt controleren/aanpassen.
"""
import math

E = 210000.0      # N/mm2  NEN-EN 1993-1-1 3.2.6
G = 81000.0       # N/mm2
GAMMA_STAAL = 78.5  # kN/m3  NEN-EN 1991-1-1 tabel A.4

# NEN-EN 1993-1-1 tabel 3.1 (EN 10025-2 / EN 10210-1 / EN 10219-1)
# staal: ((fy t<=40, fu t<=40), (fy 40<t<=80, fu 40<t<=80))
STAALSOORTEN = {
    "S235": ((235, 360), (215, 360)),
    "S275": ((275, 430), (255, 410)),
    "S355": ((355, 510), (335, 470)),
    "S420": ((420, 520), (390, 520)),
    "S460": ((460, 540), (430, 540)),
}
# NEN-EN 1993-1-8 tabel 4.1 correlatiefactor hoeklassen
BETA_W = {"S235": 0.80, "S275": 0.85, "S355": 0.90, "S420": 1.00, "S460": 1.00}


def sterkte(staal, t):
    (fy1, fu1), (fy2, fu2) = STAALSOORTEN[staal]
    if t <= 40:
        return fy1, fu1
    if t <= 80:
        return fy2, fu2
    raise ValueError("Plaatdikte > 80 mm buiten tabel 3.1")


def epsilon(fy):
    return math.sqrt(235.0 / fy)


# NEN-EN 1993-1-1 NB 6.1(1): partiele factoren
GAMMA_M0 = 1.00
GAMMA_M1 = 1.00
GAMMA_M2 = 1.25

# NEN-EN 1990 + NB tabel NB.4 - A1.2(B): (gG;6.10a, gQ;6.10a, xi*gG;6.10b, gQ;6.10b)
GEVOLGKLASSEN = {
    "CC1": (1.20, 1.35, 1.10, 1.35),
    "CC2": (1.35, 1.50, 1.20, 1.50),
    "CC3": (1.50, 1.65, 1.30, 1.65),
}

# NEN-EN 1990 + NB tabel NB.2 - A1.1: psi0, psi1, psi2
CATEGORIEEN = {
    "A - Woongebouwen": (0.4, 0.5, 0.3),
    "B - Kantoren": (0.5, 0.5, 0.3),
    "C - Bijeenkomstruimten": (0.6, 0.7, 0.6),
    "D - Winkelruimten": (0.4, 0.7, 0.6),
    "E - Opslagruimten": (1.0, 0.9, 0.8),
    "F - Verkeer voertuig <= 30 kN": (0.7, 0.7, 0.6),
    "G - Verkeer 30 - 160 kN": (0.7, 0.5, 0.3),
    "H - Daken": (0.0, 0.0, 0.0),
    "Sneeuw": (0.0, 0.2, 0.0),
    "Wind": (0.0, 0.2, 0.0),
}

# NEN-EN 1993-1-1 tabel 6.3/6.5 imperfectiefactoren kipkrommen
ALPHA_LT = {"a": 0.21, "b": 0.34, "c": 0.49, "d": 0.76}
LAMBDA_LT0 = 0.4   # 6.3.2.3 (NB: aanbevolen waarde)
BETA_LT = 0.75

# Bruikbaarheid NEN-EN 1990 NB A1.4 (vloeren): u_max <= 0,004 L ; u_bij <= 0,003 L
DOORBUIGING_TOT = 0.004
DOORBUIGING_BIJ = 0.003

# Kip: standaardwaarden C1, C2, C3 (k = kw = 1, NCCI SN003)
KIP_C = {
    "Gelijkmatig verdeeld": (1.127, 0.454, 0.525),
    "Puntlast midden": (1.348, 0.630, 0.411),
    "Constant moment": (1.000, 0.000, 1.000),
}

NORMVERWIJZINGEN = [
    ("NEN-EN 1990+A1+A1/C2 + NB", "Grondslagen: belastingcombinaties 6.10a/6.10b, gevolgklassen, psi-factoren, doorbuigingseisen"),
    ("NEN-EN 1991-1-1 + NB", "Volumieke gewichten (staal 78,5 kN/m3), veranderlijke vloerbelastingen"),
    ("NEN-EN 1993-1-1 + C2 + NB", "Staalconstructies: materiaal (3.2), classificatie (5.5, tabel 5.2), weerstand doorsnede (6.2), kip (6.3.2)"),
    ("NEN-EN 1993-1-5 + NB", "Plooi door afschuiving: hw/tw <= 72 eps/eta (5.1)"),
    ("NEN-EN 1993-1-8 + NB", "Lassen: hoeklas vereenvoudigde methode 4.5.3.3, beta_w tabel 4.1"),
]
