"""
Webapp (localhost) voor de samengestelde stalen ligger.
Start:  python server.py   ->  opent http://localhost:5000
"""
import math
import os
import tempfile
import threading
import traceback
import webbrowser

import numpy as np
from flask import Flask, jsonify, request, send_file, send_from_directory

import doorsnede as ds
import excel_invoer
import excel_rapport
import ligger as lg
import normen as nm
import profielen as pf
import toetsing

MAP = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=os.path.join(MAP, "web"), static_url_path="/static")
POORT = 5000


# ------------------------------------------------------------- hulpfuncties
def schoon(o):
    """Maak een object JSON-veilig (numpy, inf, nan)."""
    if isinstance(o, dict):
        return {str(k): schoon(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [schoon(v) for v in o]
    if isinstance(o, np.ndarray):
        return schoon(o.tolist())
    if isinstance(o, (np.floating, float)):
        f = float(o)
        return None if math.isinf(f) or math.isnan(f) else f
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def delen_json(delen):
    return [{"nr": d.nr, "naam": d.vorm.naam, "staal": d.staal, "fy": d.fy, "fu": d.fu,
             "A": d.A, "polys": [[t, [[round(p[0], 2), round(p[1], 2)] for p in pts]]
                                 for t, pts in d.polys]} for d in delen]


EIG_VELDEN = ["A", "h", "b", "zel", "zpl", "Iy", "Iz", "Wel_boven", "Wel_onder", "Wpl", "Wel_z",
              "Wpl_z", "Mel", "Mpl", "Av", "It", "Iw", "zs", "massa", "eigengewicht", "fy_ref",
              "ymin", "ymax", "zmin", "zmax", "symmetrisch", "gesloten"]


def inv_uit_json(d):
    return excel_invoer.maak_inv(d.get("velden", {}), d.get("puntlasten", []),
                                 d.get("onderdelen", []))


# ----------------------------------------------------------------- routes
@app.route("/")
def index():
    return send_from_directory(os.path.join(MAP, "web"), "index.html")


@app.route("/api/lijsten")
def lijsten():
    return jsonify({
        "types": pf.TYPES,
        "profielen": {t: pf.profiel_lijst(t) for t in pf.TYPES},
        "staal": list(nm.STAALSOORTEN),
        "cc": list(nm.GEVOLGKLASSEN),
        "categorieen": {k: v for k, v in nm.CATEGORIEEN.items()},
        "systemen": lg.SYSTEMEN,
        "plaatsingen": excel_invoer.PLAATSINGEN,
        "normen": nm.NORMVERWIJZINGEN,
    })


@app.route("/api/doorsnede", methods=["POST"])
def doorsnede():
    try:
        d = request.get_json()
        inv = inv_uit_json(d)
        delen, meld = ds.bouw_doorsnede(inv["onderdelen"])
        eig = ds.eigenschappen(delen)
        kp, _ = ds.classificeer(delen, eig, +1)
        kn, _ = ds.classificeer(delen, eig, -1)
        return jsonify(schoon({"delen": delen_json(delen), "meldingen": meld,
                               "eig": {k: eig[k] for k in EIG_VELDEN},
                               "klasse_pos": kp, "klasse_neg": kn}))
    except Exception as e:
        return jsonify({"fout": str(e)}), 400


@app.route("/api/bereken", methods=["POST"])
def bereken():
    try:
        inv = inv_uit_json(request.get_json())
        R = toetsing.bereken(inv)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"fout": str(e)}), 400
    x = R["rG"]["x"]
    stap = max(1, len(x) // 200)
    idx = list(range(0, len(x), stap))
    if idx[-1] != len(x) - 1:
        idx.append(len(x) - 1)
    uit = {
        "voldoet": R["voldoet"], "max_uc": R["max_uc"], "toetsen": R["toetsen"],
        "meldingen": R["meldingen"], "delen": delen_json(R["delen"]),
        "eig": {k: R["eig"][k] for k in EIG_VELDEN},
        "klasse_pos": R["klasse_pos"], "klasse_neg": R["klasse_neg"],
        "class_pos": R["class_pos"], "class_neg": R["class_neg"],
        "MRd_pos": R["MRd_pos"], "MRd_neg": R["MRd_neg"], "Vpl_Rd": R["Vpl_Rd"],
        "MEd_pos": R["MEd_pos"], "MEd_neg": R["MEd_neg"], "VEd": R["VEd"],
        "stappen": R["stappen"], "kip": R["kip"], "lassen": R["lassen"],
        "doorbuiging": R["doorbuiging"], "combis": R["combis"], "qG_tot": R["qG_tot"],
        "steun": R["steun"], "Ltot": R["Ltot"],
        "reacties": [{"x": g[0], "RG": g[1], "RQ": q[1]}
                     for g, q in zip(R["rG"]["reacties"], R["rQ"]["reacties"])],
        "x": x[idx],
        "M": {n: u["M"][idx] for n, u in R["uitv"].items()},
        "V": {n: u["V"][idx] for n, u in R["uitv"].items()},
        "w_tot": (R["rG"]["w"] + R["rQ"]["w"])[idx], "w_Q": R["rQ"]["w"][idx],
        "delen_info": [{"nr": d.nr, "naam": d.vorm.naam, "staal": d.staal, "t": d.vorm.tmax,
                        "fy": d.fy, "fu": d.fu, "A": d.A_, "zc": d.zc_, "Av": d.vorm.Av}
                       for d in R["delen"]],
    }
    return jsonify(schoon(uit))


@app.route("/api/rapport", methods=["POST"])
def rapport():
    try:
        inv = inv_uit_json(request.get_json())
        R = toetsing.bereken(inv)
        naam = "".join(c for c in (inv["positie"] or "ligger") if c.isalnum() or c in " -_").strip()
        pad = os.path.join(tempfile.mkdtemp(), "Rapport_%s.xlsx" % (naam or "ligger"))
        excel_rapport.schrijf_rapport(R, pad)
        return send_file(pad, as_attachment=True, download_name=os.path.basename(pad))
    except Exception as e:
        traceback.print_exc()
        return jsonify({"fout": str(e)}), 400


if __name__ == "__main__":
    url = "http://localhost:%d" % POORT
    print("\n  Samengestelde stalen ligger draait op  %s\n  (sluit dit venster om te stoppen)\n" % url)
    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=POORT, debug=False)
