"""Test van de web-API met de Flask test-client."""
from server import app

c = app.test_client()
assert c.get("/").status_code == 200
L = c.get("/api/lijsten").get_json()
print("types:", len(L["types"]), "profielen HEA:", len(L["profielen"]["HEA"]))

velden = {"cc": "CC2", "categorie": "B - Kantoren", "systeem": "Ligger op 2 steunpunten",
          "L": "6000", "kip": "Nee", "momentlijn": "Gelijkmatig verdeeld", "aangrijping": "Bovenzijde",
          "kipkromme": "Auto", "eigengewicht": "Ja", "qG": "5", "qQ": "10", "gM0": 1, "gM1": 1,
          "gM2": 1.25, "f_tot": 0.004, "f_bij": 0.003, "zeeg": 0, "psi0": ""}
presets = {
    "koker": [dict(type="SHS_warm", profiel="SHS 200x10", orientatie="Staand", plaatsing="Stapel"),
              dict(type="Plaat", b=300, t=15, orientatie="Horizontaal", plaatsing="Stapel", las_a=5, las_n=2)],
    "gelast": [dict(type="Plaat", b=300, t=15, orientatie="Horizontaal", plaatsing="Stapel"),
               dict(type="Plaat", b=400, t=10, orientatie="Verticaal", plaatsing="Handmatig", dy=-110, dz=-215, las_a=5, las_n=2),
               dict(type="Plaat", b=400, t=10, orientatie="Verticaal", plaatsing="Handmatig", dy=110, dz=-215, las_a=5, las_n=2),
               dict(type="Plaat", b=300, t=15, orientatie="Horizontaal", plaatsing="Handmatig", dy=0, dz=-422.5, las_a=5, las_n=2)],
}
for naam, ond in presets.items():
    ond = [dict(o, nr=i + 1, actief="Ja", staal="S355") for i, o in enumerate(ond)]
    body = {"velden": velden, "puntlasten": [{"x": "3000", "G": "0", "Q": "10"}], "onderdelen": ond}
    r = c.post("/api/doorsnede", json=body)
    print(naam, "doorsnede", r.status_code, r.get_json().get("fout"), r.get_json().get("meldingen"))
    r = c.post("/api/bereken", json=body)
    j = r.get_json()
    print(naam, "bereken", r.status_code, j.get("fout"), j.get("voldoet"), round(j.get("max_uc", 0), 3))
    r = c.post("/api/rapport", json=body)
    print(naam, "rapport", r.status_code, r.headers.get("Content-Disposition"), len(r.data))
