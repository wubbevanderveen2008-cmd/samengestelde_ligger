"""
Volledige berekening: doorsnede -> belastingen -> krachtsverdeling -> toetsingen.
Toetsingen volgens NEN-EN 1993-1-1 (+NB), NEN-EN 1993-1-5, NEN-EN 1993-1-8, NEN-EN 1990 (+NB).
"""
import math
import numpy as np
import normen as nm
import doorsnede as ds
import ligger as lg


def bereken(inv):
    """inv: dict uit excel_invoer.lees_invoer(). Geeft resultaat-dict."""
    R = {"invoer": inv, "meldingen": [], "toetsen": [], "stappen": []}
    st = R["stappen"]
    gM0, gM1, gM2 = inv["gM0"], inv["gM1"], inv["gM2"]

    # ------------------------------------------------------------ doorsnede
    delen, meld = ds.bouw_doorsnede(inv["onderdelen"])
    R["meldingen"] += meld
    eig = ds.eigenschappen(delen)
    R["delen"], R["eig"] = delen, eig
    if not eig["symmetrisch"]:
        R["meldingen"].append("Doorsnede is niet symmetrisch om de verticale as: scheve "
                              "buiging/torsie door excentriciteit is NIET meegenomen.")
    EI = nm.E * eig["Iy"]

    kl_pos, cls_pos = ds.classificeer(delen, eig, +1)
    kl_neg, cls_neg = ds.classificeer(delen, eig, -1)
    R["klasse_pos"], R["klasse_neg"] = kl_pos, kl_neg
    R["class_pos"], R["class_neg"] = cls_pos, cls_neg

    def M_Rd(klasse):
        return (eig["Mpl"] if klasse <= 2 else eig["Mel"]) / gM0

    MRd_pos, MRd_neg = M_Rd(kl_pos), M_Rd(kl_neg)
    Vpl_Rd = eig["Vpl_kracht"] / gM0
    R.update(MRd_pos=MRd_pos, MRd_neg=MRd_neg, Vpl_Rd=Vpl_Rd)
    st.append(("Doorsnedeklasse positief moment (druk boven)", "tabel 5.2", "klasse %d" % kl_pos))
    st.append(("Doorsnedeklasse negatief moment (druk onder)", "tabel 5.2", "klasse %d" % kl_neg))
    for kl, MRd, nmw in ((kl_pos, MRd_pos, "+"), (kl_neg, MRd_neg, "-")):
        if kl <= 2:
            st.append(("Mc,Rd%s = Mpl,Rd = sum(fy,i * Wpl,i) / gM0" % nmw, "6.2.5 (6.13)",
                       "%.1f kNm" % (MRd / 1e6)))
        else:
            st.append(("Mc,Rd%s = Mel,Rd = min(fy,i * Iy / zmax,i) / gM0" % nmw, "6.2.5 (6.14)",
                       "%.1f kNm" % (MRd / 1e6)))
    st.append(("Vpl,Rd = sum(Av,i * fy,i / sqrt(3)) / gM0", "6.2.6 (6.18)",
               "Av = %.0f mm2 -> %.1f kN" % (eig["Av"], Vpl_Rd / 1e3)))

    # ------------------------------------------------------------ systeem
    Ltot, steun = lg.steunpunten(inv["systeem"], inv["L"], inv.get("Lo", 0.0))
    R["Ltot"], R["steun"] = Ltot, steun

    qG = inv["qG"] + (eig["eigengewicht"] if inv["eigengewicht"] else 0.0)
    qQ = inv["qQ"]
    PG = [(p["x"], p["G"] * 1e3) for p in inv["puntlasten"]]
    PQ = [(p["x"], p["Q"] * 1e3) for p in inv["puntlasten"]]
    for x, _ in PG:
        if x < 0 or x > Ltot:
            R["meldingen"].append("Puntlast op x = %.0f mm ligt buiten de ligger." % x)
    rG = lg.los_op(Ltot, steun, EI, qG, PG)
    rQ = lg.los_op(Ltot, steun, EI, qQ, PQ)
    R["rG"], R["rQ"] = rG, rQ
    R["qG_tot"] = qG

    gGa, gQa, gGb, gQb = nm.GEVOLGKLASSEN[inv["cc"]]
    psi0 = inv["psi0"]
    combis = {
        "6.10a": (gGa, gQa * psi0),
        "6.10b": (gGb, gQb),
    }
    R["combis"] = combis
    st.append(("Combinatie 6.10a: %.2f G + %.2f x %.1f Q" % (gGa, gQa, psi0),
               "NEN-EN 1990 NB tabel A1.2(B)", inv["cc"]))
    st.append(("Combinatie 6.10b: %.2f G + %.2f Q" % (gGb, gQb),
               "NEN-EN 1990 NB tabel A1.2(B)", inv["cc"]))
    x = rG["x"]
    uitv = {}
    for naam, (fg, fq) in combis.items():
        uitv[naam] = {"M": fg * rG["M"] + fq * rQ["M"], "V": fg * rG["V"] + fq * rQ["V"]}
    R["uitv"] = uitv
    Mmax = max(u["M"].max() for u in uitv.values())
    Mmin = min(u["M"].min() for u in uitv.values())
    Vmax = max(abs(u["V"]).max() for u in uitv.values())
    R.update(MEd_pos=max(Mmax, 0.0), MEd_neg=min(Mmin, 0.0), VEd=Vmax)

    toets = R["toetsen"]

    def voeg(naam, artikel, Ed, Rd, eenheid, opm=""):
        uc = (Ed / Rd) if Rd and Rd > 0 else (math.inf if Ed > 0 else 0.0)
        toets.append({"naam": naam, "artikel": artikel, "Ed": Ed, "Rd": Rd, "eenheid": eenheid,
                      "uc": uc, "ok": uc <= 1.0 + 1e-9, "opm": opm})

    # ------------------------------------------------- klasse 4 melding
    for kl, nmw in ((kl_pos, "positief"), (kl_neg, "negatief")):
        if kl == 4:
            R["meldingen"].append("Doorsnede is KLASSE 4 bij %s moment: effectieve doorsnede "
                                  "(NEN-EN 1993-1-5) is niet in deze app opgenomen. "
                                  "Toetsing is NIET geldig - kies dikkere platen." % nmw)

    # ---------------------------------------------- 6.2.5 buiging
    if R["MEd_pos"] > 1e-3 or R["MEd_neg"] >= -1e-3:
        voeg("Buiging positief moment My,Ed+", "NEN-EN 1993-1-1 6.2.5", R["MEd_pos"] / 1e6,
             MRd_pos / 1e6, "kNm", "klasse %d" % kl_pos + (" - KLASSE 4!" if kl_pos == 4 else ""))
        if kl_pos == 4:
            toets[-1]["ok"] = False
    if R["MEd_neg"] < -1e-3:
        voeg("Buiging negatief moment My,Ed-", "NEN-EN 1993-1-1 6.2.5", -R["MEd_neg"] / 1e6,
             MRd_neg / 1e6, "kNm", "klasse %d" % kl_neg + (" - KLASSE 4!" if kl_neg == 4 else ""))
        if kl_neg == 4:
            toets[-1]["ok"] = False
    # ---------------------------------------------- 6.2.6 dwarskracht
    voeg("Dwarskracht Vz,Ed", "NEN-EN 1993-1-1 6.2.6", Vmax / 1e3, Vpl_Rd / 1e3, "kN")

    # ---------------------------------------------- 6.2.6(6) plooi door afschuiving
    eta = 1.0
    max_r, max_txt = 0.0, ""
    for d, el in ds.webben(delen):
        grens = 72 * d.eps / eta
        r = (el["c"] / el["t"]) / grens
        if r > max_r:
            max_r, max_txt = r, "onderdeel %d %s: hw/tw = %.1f, grens 72eps/eta = %.1f" % (
                d.nr, el["naam"], el["c"] / el["t"], grens)
    if max_r > 0:
        voeg("Plooi door afschuiving hw/tw", "NEN-EN 1993-1-1 6.2.6(6) / 1993-1-5 5.1",
             max_r, 1.0, "-", max_txt + " (eta = 1,0 conservatief)")

    # ---------------------------------------------- 6.2.8 buiging + dwarskracht
    Wpl_web = sum(d.fy * el["t"] * el["c"] ** 2 / 4 for d, el in ds.webben(delen)) / gM0
    uc_mv, txt_mv = 0.0, ""
    for naam, u in uitv.items():
        for M, V in zip(u["M"], u["V"]):
            MRd = MRd_pos if M >= 0 else MRd_neg
            rho = 0.0
            if abs(V) > 0.5 * Vpl_Rd:
                rho = (2 * abs(V) / Vpl_Rd - 1) ** 2
            MvRd = max(MRd - rho * Wpl_web, (1 - rho) * MRd) if rho > 0 else MRd
            MvRd = min(MvRd, MRd)
            uc = abs(M) / MvRd if MvRd > 0 else math.inf
            if uc > uc_mv:
                uc_mv = uc
                txt_mv = "%s: M = %.1f kNm, V = %.1f kN, rho = %.3f, MV,Rd = %.1f kNm" % (
                    naam, M / 1e6, V / 1e3, rho, MvRd / 1e6)
    voeg("Interactie buiging + dwarskracht", "NEN-EN 1993-1-1 6.2.8", uc_mv, 1.0, "-", txt_mv)

    # ---------------------------------------------- 6.3.2 kip
    R["kip"] = []
    if inv["kip_verhinderd"]:
        st.append(("Kip", "6.3.2", "kip verhinderd volgens invoer (bijv. vloer/gaording)"))
    else:
        if inv["systeem"] != "Ligger op 2 steunpunten":
            R["meldingen"].append(
                "Kip: de Mcr-formule (NCCI SN003) geldt voor een segment met gaffelopleggingen. "
                "Bij uitkraging/overstek/inklemming/2 velden moet je de kiplengte L_kip en C1 zelf "
                "verantwoorden (bijv. uitkraging met vrij einde: L_kip >= 2 L). Nu gebruikt: "
                "L_kip = %.0f mm, C1 = %.3f." % (inv["L_kip"], inv["C1"]))
        for teken, MEd, MRd, kl in ((+1, R["MEd_pos"], MRd_pos, kl_pos),
                                    (-1, -R["MEd_neg"], MRd_neg, kl_neg)):
            if MEd <= 1e-3:
                continue
            k = _kip(inv, eig, teken, MRd * gM0, gM1)
            k["MEd"] = MEd
            R["kip"].append(k)
            voeg("Kip (%s moment) Mb,Rd" % ("positief" if teken > 0 else "negatief"),
                 "NEN-EN 1993-1-1 6.3.2.3", MEd / 1e6, k["MbRd"] / 1e6, "kNm",
                 "Mcr = %.0f kNm, lambda_LT = %.3f, kromme %s, chi_LT,mod = %.3f" % (
                     k["Mcr"] / 1e6, k["lam"], k["kromme"], k["chi"]))

    # ---------------------------------------------- lassen (1993-1-8)
    R["lassen"] = []
    for d in delen[1:]:
        a = float(d.rij.get("las_a") or 0)
        n = int(float(d.rij.get("las_n") or 0))
        cons = []
        for e in delen:
            if e.nr >= d.nr:
                continue
            for c in ds.contacten(d, e):
                cons.append((e, c))
        if not cons:
            continue
        # groepeer per contactlijn
        gezien = {}
        for e, (rich, coord, a0, a1) in cons:
            key = (rich, round(coord, 2))
            gezien.setdefault(key, []).append(e)
        for (rich, coord), es in gezien.items():
            zwak = min([d] + es, key=lambda o: o.fu)
            fu = zwak.fu
            bw = nm.BETA_W[zwak.staal]
            S = ds.schuifstroom_S(delen, eig, d, rich, coord)
            v = Vmax * S / eig["Iy"]  # N/mm totaal
            if a <= 0 or n <= 0:
                R["meldingen"].append("Onderdeel %d: geen las ingevuld voor aansluiting op "
                                      "onderdeel %s." % (d.nr, ",".join(str(o.nr) for o in es)))
                continue
            FwRd = a * fu / math.sqrt(3) / (bw * gM2)  # N/mm per las
            l = {"onderdeel": d.nr, "aan": ",".join(str(o.nr) for o in es), "richting": rich,
                 "coord": coord, "S": S, "v": v, "n": n, "a": a, "fu": fu, "bw": bw,
                 "FwRd": FwRd, "vEd": v / n}
            R["lassen"].append(l)
            voeg("Hoeklas onderdeel %d aan %s (a=%g, %dx)" % (d.nr, l["aan"], a, n),
                 "NEN-EN 1993-1-8 4.5.3.3", v / n, FwRd, "N/mm",
                 "v = VEd S / Iy, S = %.0f mm3, fu = %d, beta_w = %.2f" % (S, fu, bw))
            amin = 3.0
            if a < amin:
                R["meldingen"].append("Las a = %g mm < 3 mm minimum (NEN-EN 1993-1-8 4.5.2)." % a)

    # ---------------------------------------------- doorbuiging (BGT)
    R["doorbuiging"] = []
    zeeg = inv.get("zeeg", 0.0)
    for naam, x0, x1, Lref, uitk in lg.gebieden(Ltot, steun):
        m = (x >= x0 - 1e-6) & (x <= x1 + 1e-6)
        wtot = rG["w"][m] + rQ["w"][m]
        wQ = rQ["w"][m]
        w_tot = wtot[np.argmax(abs(wtot))]
        w_bij = wQ[np.argmax(abs(wQ))]
        w_netto = w_tot - (0 if uitk else zeeg)
        lim_tot = inv["f_tot"] * Lref
        lim_bij = inv["f_bij"] * Lref
        R["doorbuiging"].append({"gebied": naam, "Lref": Lref, "w_tot": w_tot, "w_bij": w_bij,
                                 "w_netto": w_netto, "lim_tot": lim_tot, "lim_bij": lim_bij})
        voeg("Doorbuiging %s u_max (G+Q kar.%s)" % (naam, " - zeeg" if zeeg and not uitk else ""),
             "NEN-EN 1990 NB A1.4", abs(w_netto), lim_tot, "mm",
             "grens %.4f x %.0f mm" % (inv["f_tot"], Lref))
        voeg("Doorbuiging %s u_bij (Q kar.)" % naam, "NEN-EN 1990 NB A1.4", abs(w_bij), lim_bij,
             "mm", "grens %.4f x %.0f mm" % (inv["f_bij"], Lref))

    R["max_uc"] = max(t["uc"] for t in toets) if toets else 0.0
    klasse4 = 4 in (kl_pos, kl_neg if R["MEd_neg"] < -1e-3 else 1)
    R["voldoet"] = all(t["ok"] for t in toets) and not klasse4
    return R


def _kip(inv, eig, teken, Wfy, gM1):
    """Kritiek kipmoment (mono-symmetrisch, NCCI SN003 / ENV 1993-1-1 bijlage F)
    en chi_LT,mod (NEN-EN 1993-1-1 6.3.2.3)."""
    E, G = nm.E, nm.G
    L = inv["L_kip"]
    C1, C2, C3 = inv["C1"], inv["C2"], inv["C3"]
    Iz, It, Iw = eig["Iz"], eig["It"], eig["Iw"]
    Ib, Io = eig["Iz_boven"], eig["Iz_onder"]
    Ic, It_ = (Ib, Io) if teken > 0 else (Io, Ib)
    beta_f = Ic / (Ic + It_)
    hs = eig["hs"]
    zj = (0.8 if beta_f > 0.5 else 1.0) * (2 * beta_f - 1) * hs / 2
    # aangrijpingspunt belasting t.o.v. dwarskrachtcentrum, positief naar drukflens
    aangr = inv["aangrijping"]
    if aangr.startswith("Boven"):
        za = eig["zmax"]
    elif aangr.startswith("Onder"):
        za = eig["zmin"]
    else:
        za = eig["zs"]
    zg = teken * (za - eig["zs"])
    X = C2 * zg - C3 * zj
    a = math.pi ** 2 * E * Iz / L ** 2
    Mcr = C1 * a * (math.sqrt(Iw / Iz + L ** 2 * G * It / (math.pi ** 2 * E * Iz) + X ** 2) - X)
    lam = math.sqrt(Wfy / Mcr)
    kromme = inv.get("kipkromme", "Auto")
    if kromme in (None, "", "Auto"):
        if eig.get("gewalst_enkel"):
            kromme = "b" if eig["h"] / eig["b"] <= 2 else "c"   # gewalst, tabel 6.5
        else:
            kromme = "c" if eig["h"] / eig["b"] <= 2 else "d"   # gelast, tabel 6.5
    alpha = nm.ALPHA_LT[kromme]
    if lam <= nm.LAMBDA_LT0:
        chi = 1.0
        chi_mod = 1.0
        f = 1.0
    else:
        phi = 0.5 * (1 + alpha * (lam - nm.LAMBDA_LT0) + nm.BETA_LT * lam ** 2)
        chi = min(1.0, 1 / lam ** 2, 1 / (phi + math.sqrt(phi ** 2 - nm.BETA_LT * lam ** 2)))
        kc = min(1.0, 1 / math.sqrt(C1))
        f = min(1.0, 1 - 0.5 * (1 - kc) * (1 - 2 * (lam - 0.8) ** 2))
        chi_mod = min(1.0, 1 / lam ** 2, chi / f)
    return {"teken": teken, "L": L, "C1": C1, "C2": C2, "C3": C3, "zg": zg, "zj": zj,
            "beta_f": beta_f, "Mcr": Mcr, "lam": lam, "kromme": kromme, "alpha": alpha,
            "chi0": chi, "f": f, "chi": chi_mod, "MbRd": chi_mod * Wfy / gM1}
