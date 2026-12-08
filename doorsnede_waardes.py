"""Geometrische doorsnede-eigenschappen voor losse en samengestelde profielen."""
import math

import geometrie as g
import profielen as pf


MATERIALEN = {
    "S235": {"naam": "Staal S235", "rho": 7850.0},
    "C24": {"naam": "Hout C24", "rho": 420.0},
}

MAATWERK = {
    "Eigen_L": "Hoekprofiel L (eigen maten, scherpe binnenhoek)",
    "Eigen_T": "T-profiel (eigen maten)",
}


def _getal(rij, sleutel, label):
    try:
        waarde = float(str(rij.get(sleutel, "")).replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError("%s moet een getal in mm zijn." % label)
    if not math.isfinite(waarde) or waarde <= 0:
        raise ValueError("%s moet groter zijn dan 0 mm." % label)
    return waarde


def _offset(rij, sleutel):
    try:
        waarde = float(str(rij.get(sleutel, 0) or 0).replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError("%s moet een getal in mm zijn." % sleutel)
    if not math.isfinite(waarde):
        raise ValueError("%s moet een eindig getal zijn." % sleutel)
    return waarde


def _rechthoek(b, h, naam, orientatie):
    punten = g.rechthoek(b, h)
    if orientatie == "Liggend":
        punten = [g.draai_ccw(p) for p in punten]
    return naam, [(1, punten)]


def _maatwerk(rij):
    type_ = rij["type"]
    h = _getal(rij, "h", "Hoogte h")
    b = _getal(rij, "b", "Breedte b")
    t = _getal(rij, "t", "Dikte t")
    if type_ == "Eigen_L":
        if t >= min(h, b):
            raise ValueError("Bij een hoekprofiel moet t kleiner zijn dan h en b.")
        punten = [(0, 0), (b, 0), (b, t), (t, t), (t, h), (0, h)]
    else:
        tw = _getal(rij, "tw", "Lijfdikte tw")
        if t >= h or tw >= b:
            raise ValueError("Bij een T-profiel moeten tf < h en tw < b zijn.")
        punten = [(-b / 2, h / 2), (b / 2, h / 2), (b / 2, h / 2 - t),
                  (tw / 2, h / 2 - t), (tw / 2, -h / 2),
                  (-tw / 2, -h / 2), (-tw / 2, h / 2 - t),
                  (-b / 2, h / 2 - t)]
    y0, y1, z0, z1 = min(p[0] for p in punten), max(p[0] for p in punten), \
        min(p[1] for p in punten), max(p[1] for p in punten)
    punten = [(y - (y0 + y1) / 2, z - (z0 + z1) / 2) for y, z in punten]
    orientatie = rij.get("orientatie", "Basis")
    if orientatie == "Spiegel horizontaal":
        punten = [g.spiegel_y(p) for p in punten]
        punten.reverse()
    elif orientatie == "Spiegel verticaal":
        punten = [(p[0], -p[1]) for p in punten]
        punten.reverse()
    elif orientatie == "Draai 180°":
        punten = [(-p[0], -p[1]) for p in punten]
    elif orientatie == "Liggend":
        punten = [g.draai_ccw(p) for p in punten]
    if g.integralen(punten)[0] < 0:
        punten.reverse()
    return ("Eigen L %gx%gx%g" % (h, b, t) if type_ == "Eigen_L"
            else "Eigen T %gx%gx%gx%g" % (h, b, t, tw)), [(1, punten)]


def _vorm(rij):
    materiaal = rij.get("materiaal", "S235")
    if materiaal not in MATERIALEN:
        raise ValueError("Onbekend materiaal: %s" % materiaal)
    type_ = rij.get("type")
    orientatie = rij.get("orientatie", "Staand")
    if materiaal == "C24":
        if type_ != "Hout_C24":
            raise ValueError("C24 gebruikt een rechthoekige doorsnede met eigen b en h.")
        b = _getal(rij, "b", "Breedte b")
        h = _getal(rij, "h", "Hoogte h")
        naam, polys = _rechthoek(b, h, "Hout C24 %gx%g" % (h, b), orientatie)
    elif type_ in MAATWERK:
        naam, polys = _maatwerk(rij)
    else:
        if type_ not in pf.TYPES:
            raise ValueError("Onbekend profieltype: %s" % type_)
        b = h = t = tf = None
        if type_ == "Plaat":
            b, t = _getal(rij, "b", "Breedte b"), _getal(rij, "t", "Dikte t")
        if type_ == "Eigen_I":
            h = _getal(rij, "h", "Hoogte h")
            b = _getal(rij, "b", "Breedte b")
            tw = _getal(rij, "t", "Lijfdikte tw")
            tf = _getal(rij, "tf", "Flensdikte tf")
            if tw >= b or 2 * tf >= h:
                raise ValueError("Bij een gelast I-profiel moeten tw < b en 2 × tf < h zijn.")
        elif type_ == "Eigen_koker":
            h = _getal(rij, "h", "Hoogte h")
            b = _getal(rij, "b", "Breedte b")
            t = _getal(rij, "t", "Wanddikte t")
            if 2 * t >= min(h, b):
                raise ValueError("Bij een gelaste koker moet 2 × t kleiner zijn dan h en b.")
        vorm = pf.maak_vorm(type_, rij.get("profiel"), b, h, t, tf, orientatie)
        naam, polys = vorm.naam, vorm.polys
    oppervlakte = g.som_integralen(polys)[0]
    if not math.isfinite(oppervlakte) or oppervlakte <= 0:
        raise ValueError("Het profiel heeft geen geldige positieve oppervlakte.")
    return {"naam": naam, "materiaal": materiaal, "rho": MATERIALEN[materiaal]["rho"],
            "polys": [(teken, list(punten)) for teken, punten in polys]}


def _bbox(polys):
    return g.bbox(polys)


def _overlap(polys_a, polys_b):
    ay0, ay1, az0, az1 = _bbox(polys_a)
    by0, by1, bz0, bz1 = _bbox(polys_b)
    y0, y1 = max(ay0, by0), min(ay1, by1)
    z0, z1 = max(az0, bz0), min(az1, bz1)
    if y1 - y0 <= 0.01 or z1 - z0 <= 0.01:
        return False
    stappen = 40
    for i in range(stappen):
        y = y0 + (i + 0.5) * (y1 - y0) / stappen
        for j in range(stappen):
            z = z0 + (j + 0.5) * (z1 - z0) / stappen
            punt = (y, z)
            if g.punt_in_polys(punt, polys_a) and g.punt_in_polys(punt, polys_b):
                return True

    randen_a, randen_b = g.randen(polys_a), g.randen(polys_b)
    schaal = max(y1 - y0, z1 - z0, 1.0)
    for p, q in randen_a:
        ry, rz = q[0] - p[0], q[1] - p[1]
        parameters = [0.0, 1.0]
        for r, s in randen_b:
            sy, sz = s[0] - r[0], s[1] - r[1]
            noemer = ry * sz - rz * sy
            if abs(noemer) <= 1e-12 * max(math.hypot(ry, rz) * math.hypot(sy, sz), 1.0):
                continue
            dy, dz = r[0] - p[0], r[1] - p[1]
            t = (dy * sz - dz * sy) / noemer
            u = (dy * rz - dz * ry) / noemer
            if 0 <= t <= 1 and 0 <= u <= 1:
                parameters.append(t)
        parameters = sorted(set(parameters))
        lengte = math.hypot(ry, rz)
        if lengte <= 1e-12:
            continue
        for t0, t1 in zip(parameters, parameters[1:]):
            if t1 - t0 <= 1e-12:
                continue
            t = (t0 + t1) / 2
            midden = (p[0] + t * ry, p[1] + t * rz)
            for afstand in (schaal * 1e-9, schaal * 1e-7, schaal * 1e-5):
                for teken in (-1, 1):
                    punt = (midden[0] - teken * rz / lengte * afstand,
                            midden[1] + teken * ry / lengte * afstand)
                    if g.punt_in_polys(punt, polys_a) and g.punt_in_polys(punt, polys_b):
                        return True
    return False


def bouw_doorsnede(rijen):
    if not isinstance(rijen, list) or not rijen:
        raise ValueError("Voeg ten minste één onderdeel toe.")
    if len(rijen) > 20:
        raise ValueError("Een doorsnede kan maximaal 20 onderdelen bevatten.")

    delen = []
    z_stapel = 0.0
    eerste_stapel = True
    for i, rij in enumerate(rijen):
        deel = _vorm(rij)
        y0, y1, z0, z1 = _bbox(deel["polys"])
        hoogte, breedte = z1 - z0, y1 - y0
        plaatsing = rij.get("plaatsing", "Stapel")
        dy, dz = _offset(rij, "dy"), _offset(rij, "dz")

        if plaatsing == "Stapel":
            if eerste_stapel:
                z_stapel = 0.0
                eerste_stapel = False
            verplaatsing = (dy, z_stapel - hoogte / 2 + dz)
            z_stapel -= hoogte - dz
        elif plaatsing == "Handmatig":
            verplaatsing = (dy, dz)
        else:
            try:
                ref_nr = int(rij.get("ref", 0))
                ref = delen[ref_nr - 1]
            except (TypeError, ValueError, IndexError):
                raise ValueError("Onderdeel %d: kies een geldig eerder onderdeel als referentie." % (i + 1))
            ry0, ry1, rz0, rz1 = _bbox(ref["polys"])
            if plaatsing == "Onder":
                verplaatsing = ((ry0 + ry1) / 2 + dy, rz0 - hoogte / 2 + dz)
            elif plaatsing == "Boven op":
                verplaatsing = ((ry0 + ry1) / 2 + dy, rz1 + hoogte / 2 + dz)
            elif plaatsing == "Links tegen":
                verplaatsing = (ry0 - breedte / 2 + dy, (rz0 + rz1) / 2 + dz)
            elif plaatsing == "Rechts tegen":
                verplaatsing = (ry1 + breedte / 2 + dy, (rz0 + rz1) / 2 + dz)
            else:
                raise ValueError("Onbekende plaatsing bij onderdeel %d." % (i + 1))

        deel["polys"] = [
            (teken, [(y + verplaatsing[0], z + verplaatsing[1]) for y, z in punten])
            for teken, punten in deel["polys"]
        ]
        delen.append(deel)

    for i, deel in enumerate(delen):
        for j, ander in enumerate(delen[i + 1:], start=i + 1):
            if _overlap(deel["polys"], ander["polys"]):
                raise ValueError("Onderdelen %d en %d overlappen. Pas de plaatsing aan; overlap wordt niet dubbel geteld."
                                 % (i + 1, j + 1))

    ymin = min(_bbox(deel["polys"])[0] for deel in delen)
    zmin = min(_bbox(deel["polys"])[2] for deel in delen)
    for deel in delen:
        deel["polys"] = [
            (teken, [(y - ymin, z - zmin) for y, z in punten])
            for teken, punten in deel["polys"]
        ]

    A = Qy = Qz = Jyy = Jzz = Jyz = massa = 0.0
    json_delen = []
    for deel in delen:
        a, qy, qz, jyy, jzz, jyz = g.som_integralen(deel["polys"])
        A += a
        Qy += qy
        Qz += qz
        Jyy += jyy
        Jzz += jzz
        Jyz += jyz
        massa += a * 1e-6 * deel["rho"]
        json_delen.append({
            "naam": deel["naam"],
            "materiaal": MATERIALEN[deel["materiaal"]]["naam"],
            "A": a,
            "polys": [[teken, [[round(y, 4), round(z, 4)] for y, z in punten]]
                      for teken, punten in deel["polys"]],
        })

    yc, zc = Qy / A, Qz / A
    Iy, Iz = Jzz - A * zc ** 2, Jyy - A * yc ** 2
    Iyz = Jyz - A * yc * zc
    ymin, ymax, zmin, zmax = g.bbox([p for deel in delen for p in deel["polys"]])
    b, h = ymax - ymin, zmax - zmin
    eig = {
        "A": A, "b": b, "h": h, "yc": yc, "zc": zc,
        "Iy": Iy, "Iz": Iz, "Iyz": Iyz,
        "Wel_boven": Iy / (zmax - zc), "Wel_onder": Iy / (zc - zmin),
        "Wel_links": Iz / (yc - ymin), "Wel_rechts": Iz / (ymax - yc),
        "ry": math.sqrt(Iy / A), "rz": math.sqrt(Iz / A),
        "massa": massa, "eigengewicht": massa * 9.80665 / 1000,
    }
    return {"delen": json_delen, "eig": eig}
