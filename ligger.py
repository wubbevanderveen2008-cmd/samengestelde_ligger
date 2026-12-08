"""
Liggerberekening met eindige elementen (Euler-Bernoulli, 2 knopen, w en theta).
Eenheden: N, mm  (1 kN/m = 1 N/mm).  Belasting omlaag positief in de invoer.
Momentconventie: positief = trek onderzijde (veldmoment).
"""
import numpy as np

SYSTEMEN = {
    "Ligger op 2 steunpunten": "Scharnier links, rol rechts; lengte = L",
    "Ligger op 2 steunpunten met overstek": "Steunpunten op x=0 en x=L, overstek Lo rechts",
    "Uitkraging (inklemming links)": "Inklemming op x=0, vrij einde op x=L",
    "Ingeklemd - ingeklemd": "Inklemming op x=0 en x=L",
    "Ingeklemd - scharnier": "Inklemming op x=0, rol op x=L",
    "Doorgaande ligger 2 gelijke velden": "Steunpunten op x=0, L en 2L",
}


def steunpunten(systeem, L, Lo=0.0):
    """Geeft (totale lengte, [(x, 'scharnier'|'inklemming')])."""
    if systeem == "Ligger op 2 steunpunten":
        return L, [(0.0, "scharnier"), (L, "scharnier")]
    if systeem == "Ligger op 2 steunpunten met overstek":
        return L + Lo, [(0.0, "scharnier"), (L, "scharnier")]
    if systeem == "Uitkraging (inklemming links)":
        return L, [(0.0, "inklemming")]
    if systeem == "Ingeklemd - ingeklemd":
        return L, [(0.0, "inklemming"), (L, "inklemming")]
    if systeem == "Ingeklemd - scharnier":
        return L, [(0.0, "inklemming"), (L, "scharnier")]
    if systeem == "Doorgaande ligger 2 gelijke velden":
        return 2 * L, [(0.0, "scharnier"), (L, "scharnier"), (2 * L, "scharnier")]
    raise ValueError("Onbekend systeem: %s" % systeem)


def los_op(Ltot, steun, EI, q, puntlasten, n=400):
    """q: gelijkmatig verdeelde last [N/mm] over de hele lengte (omlaag +).
    puntlasten: [(x, F[N])] omlaag +.
    Geeft dict met x, M [Nmm], V [N], w [mm, omlaag +], reacties."""
    xs = set(np.linspace(0, Ltot, n + 1).round(6))
    xs.update(round(x, 6) for x, _ in steun)
    xs.update(round(min(max(x, 0), Ltot), 6) for x, _ in puntlasten)
    x = np.array(sorted(xs))
    nk = len(x)
    K = np.zeros((2 * nk, 2 * nk))
    F = np.zeros(2 * nk)
    for e in range(nk - 1):
        le = x[e + 1] - x[e]
        k = EI / le ** 3 * np.array([[12, 6 * le, -12, 6 * le],
                                     [6 * le, 4 * le ** 2, -6 * le, 2 * le ** 2],
                                     [-12, -6 * le, 12, -6 * le],
                                     [6 * le, 2 * le ** 2, -6 * le, 4 * le ** 2]])
        idx = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        K[np.ix_(idx, idx)] += k
        F[idx] += _feq(q, le)
    for xp, P in puntlasten:
        i = int(np.argmin(abs(x - xp)))
        F[2 * i] -= P
    vast = []
    for xs_, soort in steun:
        i = int(np.argmin(abs(x - xs_)))
        vast.append(2 * i)
        if soort == "inklemming":
            vast.append(2 * i + 1)
    vrij = [i for i in range(2 * nk) if i not in vast]
    u = np.zeros(2 * nk)
    u[vrij] = np.linalg.solve(K[np.ix_(vrij, vrij)], F[vrij])
    reactie = K @ u - F
    M = np.zeros(nk)
    V_links = np.zeros(nk)   # dwarskracht net links van knoop
    V_rechts = np.zeros(nk)  # dwarskracht net rechts van knoop
    for e in range(nk - 1):
        le = x[e + 1] - x[e]
        k = EI / le ** 3 * np.array([[12, 6 * le, -12, 6 * le],
                                     [6 * le, 4 * le ** 2, -6 * le, 2 * le ** 2],
                                     [-12, -6 * le, 12, -6 * le],
                                     [6 * le, 2 * le ** 2, -6 * le, 4 * le ** 2]])
        ue = u[2 * e:2 * e + 4]
        f = k @ ue - _feq(q, le)
        V_rechts[e] = f[0]
        V_links[e + 1] = -f[2]
        M[e] = -f[1]
        M[e + 1] = f[3]
    V = np.where(abs(V_links) > abs(V_rechts), V_links, V_rechts)
    reacties = []
    for xs_, soort in steun:
        i = int(np.argmin(abs(x - xs_)))
        reacties.append((xs_, reactie[2 * i], reactie[2 * i + 1] if soort == "inklemming" else 0.0))
    return {"x": x, "M": M, "V": V, "w": -u[0::2], "reacties": reacties}


def _feq(q, le):
    # equivalente knoopbelasting (q omlaag -> negatief in w-richting)
    return np.array([-q * le / 2, -q * le ** 2 / 12, -q * le / 2, q * le ** 2 / 12])


def gebieden(Ltot, steun):
    """Velden tussen steunpunten en vrije uiteinden voor de doorbuigingstoets.
    Geeft [(naam, x0, x1, L_ref, is_uitkraging)]."""
    xs = sorted(x for x, _ in steun)
    uit = []
    if xs[0] > 1e-6:
        uit.append(("Overstek links", 0.0, xs[0], 2 * xs[0], True))
    for i in range(len(xs) - 1):
        uit.append(("Veld %d" % (i + 1), xs[i], xs[i + 1], xs[i + 1] - xs[i], False))
    if Ltot - xs[-1] > 1e-6:
        uit.append(("Uitkraging" if len(xs) == 1 else "Overstek rechts", xs[-1], Ltot,
                    2 * (Ltot - xs[-1]), True))
    return uit
