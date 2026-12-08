"""Python-desktopapp voor geometrische doorsnede-eigenschappen."""
import tkinter as tk
from tkinter import ttk

import doorsnede_waardes as dw
import profielen as pf


KLEUREN = ["#3979a8", "#d08b37", "#55906c", "#8668a8", "#b35a54", "#4b9a9a"]
MATERIAAL_LABELS = {"S235": "Staal S235", "C24": "Hout C24"}
PLAATSINGEN = ("Stapel", "Onder", "Boven op", "Links tegen", "Rechts tegen", "Handmatig")
MAATWERK_VELDEN = {
    "Plaat": ("b", "t"),
    "Eigen_I": ("h", "b", "t", "tf"),
    "Eigen_koker": ("h", "b", "t"),
    "Eigen_L": ("h", "b", "t"),
    "Eigen_T": ("h", "b", "t", "tw"),
}
MAAT_LABELS = {
    "b": "Breedte b [mm]",
    "h": "Hoogte h [mm]",
    "t": "Dikte t [mm]",
    "tf": "Flensdikte tf [mm]",
    "tw": "Lijfdikte tw [mm]",
}


def nieuw_onderdeel(**waarden):
    deel = {
        "materiaal": "S235", "type": "HEA", "profiel": "HEA 200",
        "b": 200, "h": 300, "t": 10, "tf": 15, "tw": 8,
        "orientatie": "Staand", "plaatsing": "Stapel", "ref": "1",
        "dy": 0, "dz": 0,
    }
    deel.update(waarden)
    return deel


class DoorsnedeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Doorsnede calculator - C24 en S235")
        self.geometry("1320x850")
        self.minsize(900, 600)
        self.section_types = dict(pf.TYPES)
        self.section_types.update(dw.MAATWERK)
        self.onderdelen = [nieuw_onderdeel()]
        self.resultaat = None
        self._timer = None

        ttk.Label(self, text="Doorsnede calculator",
                  font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=14, pady=(12, 0))
        ttk.Label(self, text="Doorsnede-eigenschappen van hout C24 en staal S235",
                  foreground="#526270").pack(anchor="w", padx=14, pady=(0, 10))

        inhoud = ttk.Panedwindow(self, orient="horizontal")
        inhoud.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        links = ttk.Frame(inhoud, padding=(0, 0, 8, 0))
        rechts = ttk.Frame(inhoud, padding=(8, 0, 0, 0))
        inhoud.add(links, weight=3)
        inhoud.add(rechts, weight=2)
        self._bouw_invoer(links)
        self._bouw_resultaat(rechts)

        self.status = tk.StringVar(value="De waardes worden automatisch bijgewerkt.")
        ttk.Label(self, textvariable=self.status, padding=(14, 4),
                  foreground="#24547a").pack(fill="x")
        self._teken_onderdelen()
        self._bereken()

    def _bouw_invoer(self, ouder):
        presets = ttk.LabelFrame(ouder, text="Voorbeelden", padding=8)
        presets.pack(fill="x", pady=(0, 8))
        for label, naam in (
            ("Hout C24", "hout"), ("Koker + onderplaat", "koker"),
            ("2 hoekprofielen", "hoeken"), ("2 UNP-profielen", "unps"),
        ):
            ttk.Button(presets, text=label,
                       command=lambda n=naam: self._preset(n)).pack(side="left", padx=3)

        self.canvas_invoer = tk.Canvas(ouder, highlightthickness=0)
        scrollbar = ttk.Scrollbar(ouder, orient="vertical", command=self.canvas_invoer.yview)
        self.canvas_invoer.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas_invoer.pack(side="left", fill="both", expand=True)
        self.onderdelen_frame = ttk.Frame(self.canvas_invoer)
        self._window = self.canvas_invoer.create_window(
            (0, 0), window=self.onderdelen_frame, anchor="nw")
        self.onderdelen_frame.bind(
            "<Configure>", lambda _e: self.canvas_invoer.configure(
                scrollregion=self.canvas_invoer.bbox("all")))
        self.canvas_invoer.bind(
            "<Configure>", lambda e: self.canvas_invoer.itemconfigure(
                self._window, width=e.width))

        acties = ttk.Frame(ouder)
        acties.pack(fill="x", pady=(6, 0))
        ttk.Button(acties, text="+ Onderdeel toevoegen",
                   command=self._voeg_onderdeel_toe).pack(side="left")
        ttk.Button(acties, text="Nieuwe doorsnede",
                   command=self._nieuw).pack(side="left", padx=6)
        ttk.Label(ouder, text="928 profielmaten in de bibliotheek, plus profielen met eigen afmetingen.",
                  foreground="#526270", wraplength=500).pack(anchor="w", pady=(6, 0))

    def _bouw_resultaat(self, ouder):
        preview = ttk.LabelFrame(ouder, text="Doorsnede (live)", padding=8)
        preview.pack(fill="both", expand=True)
        self.tekening = tk.Canvas(preview, background="white", height=330,
                                  highlightthickness=1, highlightbackground="#d9e0e7")
        self.tekening.pack(fill="both", expand=True)
        self.tekening.bind("<Configure>", lambda _e: self._teken())
        self.legenda = tk.StringVar()
        ttk.Label(preview, textvariable=self.legenda, justify="left",
                  foreground="#526270", wraplength=460).pack(fill="x", pady=(6, 10))

        tabel = ttk.LabelFrame(ouder, text="Doorsnede-waardes", padding=8)
        tabel.pack(fill="both", expand=True, pady=(8, 0))
        kolommen = ("eigenschap", "waarde", "eenheid")
        self.waardes = ttk.Treeview(tabel, columns=kolommen, show="headings", height=14)
        for kolom, tekst, breedte, anker in (
            ("eigenschap", "Eigenschap", 240, "w"),
            ("waarde", "Waarde", 125, "e"),
            ("eenheid", "Eenheid", 70, "w"),
        ):
            self.waardes.heading(kolom, text=tekst)
            self.waardes.column(kolom, width=breedte, anchor=anker)
        self.waardes.pack(fill="both", expand=True)
        ttk.Label(
            ouder,
            text="Afgeronde hoeken zijn benaderd. Controleer standaardmaten bij de leverancier. "
                 "Massa gebruikt ρ = 7.850 kg/m³ voor staal en ρmean = 420 kg/m³ voor C24. "
                 "Geen sterkte- of draagkrachttoets.",
            foreground="#526270", wraplength=520, justify="left",
        ).pack(anchor="w", pady=(8, 0))

    def _veld(self, ouder, label, waarde, gewijzigd):
        vak = ttk.Frame(ouder)
        vak.pack(side="left", fill="x", expand=True, padx=(0, 6), pady=3)
        ttk.Label(vak, text=label).pack(anchor="w")
        invoer = ttk.Entry(vak)
        invoer.insert(0, str(waarde))
        invoer.pack(fill="x")

        def bijwerken(_event=None):
            gewijzigd(invoer.get())

        invoer.bind("<KeyRelease>", bijwerken)
        invoer.bind("<FocusOut>", bijwerken)
        return vak

    def _keuze(self, ouder, label, waarden, huidig, gewijzigd):
        vak = ttk.Frame(ouder)
        vak.pack(side="left", fill="x", expand=True, padx=(0, 6), pady=3)
        ttk.Label(vak, text=label).pack(anchor="w")
        keuze = ttk.Combobox(vak, values=waarden, state="readonly")
        keuze.set(huidig)
        keuze.pack(fill="x")
        keuze.bind("<<ComboboxSelected>>", lambda _e: gewijzigd(keuze.get()))
        return vak

    def _orientaties(self, type_):
        if type_ == "Hout_C24":
            return ("Staand", "Liggend")
        if type_ == "Eigen_L":
            return ("Basis", "Spiegel horizontaal", "Spiegel verticaal", "Draai 180°")
        if type_ == "Plaat":
            return ("Horizontaal", "Verticaal")
        if type_ == "UNP":
            return ("Open rechts", "Open links", "Open boven", "Open onder")
        if type_ == "CHS":
            return ("Staand",)
        return ("Staand", "Liggend")

    def _teken_onderdelen(self):
        for widget in self.onderdelen_frame.winfo_children():
            widget.destroy()
        for index, deel in enumerate(self.onderdelen):
            kaart = ttk.LabelFrame(
                self.onderdelen_frame, text="Onderdeel %d" % (index + 1), padding=8)
            kaart.pack(fill="x", padx=4, pady=4)
            rij = ttk.Frame(kaart)
            rij.pack(fill="x")

            def materiaal_wijzig(waarde, d=deel):
                d["materiaal"] = "C24" if waarde == MATERIAAL_LABELS["C24"] else "S235"
                if d["materiaal"] == "C24":
                    d.update(type="Hout_C24", b=150, h=300, orientatie="Staand")
                else:
                    d.update(type="HEA", profiel=pf.profiel_lijst("HEA")[0],
                             orientatie="Staand")
                self._teken_onderdelen()
                self._plan_berekening()

            self._keuze(
                rij, "Materiaal", list(MATERIAAL_LABELS.values()),
                MATERIAAL_LABELS[deel["materiaal"]], materiaal_wijzig)

            if deel["materiaal"] == "C24":
                deel["type"] = "Hout_C24"
                maten = ttk.Frame(kaart)
                maten.pack(fill="x")
                self._veld(maten, "Breedte b [mm]", deel["b"],
                           lambda v, d=deel: self._set(d, "b", v))
                self._veld(maten, "Hoogte h [mm]", deel["h"],
                           lambda v, d=deel: self._set(d, "h", v))
                self._keuze(
                    maten, "Oriëntatie", self._orientaties("Hout_C24"), deel["orientatie"],
                    lambda v, d=deel: self._set(d, "orientatie", v))
            else:
                typen = ["%s — %s" % (key, value)
                         for key, value in self.section_types.items()]
                geselecteerd = "%s — %s" % (
                    deel["type"], self.section_types.get(deel["type"], deel["type"]))

                def type_wijzig(waarde, d=deel):
                    type_ = waarde.split(" — ", 1)[0]
                    d["type"] = type_
                    if type_ in pf.TYPES and pf.profiel_lijst(type_):
                        d["profiel"] = pf.profiel_lijst(type_)[0]
                    defaults = {
                        "Plaat": {"b": 200, "t": 10},
                        "Eigen_I": {"h": 400, "b": 200, "t": 8, "tf": 15},
                        "Eigen_koker": {"h": 300, "b": 200, "t": 10},
                        "Eigen_L": {"h": 100, "b": 100, "t": 10},
                        "Eigen_T": {"h": 200, "b": 150, "t": 10, "tw": 8},
                    }
                    d.update(defaults.get(type_, {}))
                    d["orientatie"] = self._orientaties(type_)[0]
                    self._teken_onderdelen()
                    self._plan_berekening()

                self._keuze(rij, "Profieltype", typen, geselecteerd, type_wijzig)

                if deel["type"] in MAATWERK_VELDEN:
                    maatrij = ttk.Frame(kaart)
                    maatrij.pack(fill="x")
                    for sleutel in MAATWERK_VELDEN[deel["type"]]:
                        label = MAAT_LABELS[sleutel]
                        if deel["type"] == "Eigen_I" and sleutel == "t":
                            label = "Lijfdikte tw [mm]"
                        if deel["type"] == "Eigen_T" and sleutel == "t":
                            label = "Flensdikte tf [mm]"
                        self._veld(
                            maatrij, label, deel[sleutel],
                            lambda v, d=deel, k=sleutel: self._set(d, k, v))
                else:
                    profielen = pf.profiel_lijst(deel["type"])
                    if deel["type"] == "Plaat":
                        profielen = []
                    if profielen:
                        if deel["profiel"] not in profielen:
                            deel["profiel"] = profielen[0]
                        profrij = ttk.Frame(kaart)
                        profrij.pack(fill="x")
                        self._keuze(
                            profrij, "Profielmaat", profielen, deel["profiel"],
                            lambda v, d=deel: self._set(d, "profiel", v))

                orientatierij = ttk.Frame(kaart)
                orientatierij.pack(fill="x")
                self._keuze(
                    orientatierij, "Oriëntatie", self._orientaties(deel["type"]),
                    deel["orientatie"],
                    lambda v, d=deel: self._set(d, "orientatie", v))

            plaatsrij = ttk.Frame(kaart)
            plaatsrij.pack(fill="x")

            def plaatsing_wijzig(waarde, d=deel):
                d["plaatsing"] = waarde
                self._teken_onderdelen()
                self._plan_berekening()

            self._keuze(plaatsrij, "Plaatsing", PLAATSINGEN, deel["plaatsing"],
                        plaatsing_wijzig)
            if index > 0 and deel["plaatsing"] not in ("Stapel", "Handmatig"):
                refs = [str(n) for n in range(1, index + 1)]
                if deel["ref"] not in refs:
                    deel["ref"] = refs[0]
                self._keuze(
                    plaatsrij, "Tegen onderdeel", refs, deel["ref"],
                    lambda v, d=deel: self._set(d, "ref", v))

            offsets = ttk.Frame(kaart)
            offsets.pack(fill="x")
            self._veld(offsets, "dy horizontaal [mm]", deel["dy"],
                       lambda v, d=deel: self._set(d, "dy", v))
            self._veld(offsets, "dz verticaal [mm]", deel["dz"],
                       lambda v, d=deel: self._set(d, "dz", v))
            ttk.Button(
                kaart, text="Verwijder onderdeel",
                command=lambda i=index: self._verwijder(i),
            ).pack(anchor="e", pady=(4, 0))

    def _set(self, deel, sleutel, waarde):
        deel[sleutel] = waarde
        self._plan_berekening()

    def _verwijder(self, index):
        del self.onderdelen[index]
        self._teken_onderdelen()
        self._plan_berekening()

    def _voeg_onderdeel_toe(self):
        self.onderdelen.append(nieuw_onderdeel(
            type="Plaat", b=200, t=10, plaatsing="Boven op"))
        self._teken_onderdelen()
        self._plan_berekening()

    def _nieuw(self):
        self.onderdelen = [nieuw_onderdeel()]
        self._teken_onderdelen()
        self._plan_berekening()

    def _preset(self, naam):
        if naam == "hout":
            self.onderdelen = [nieuw_onderdeel(
                materiaal="C24", type="Hout_C24", b=150, h=300)]
        elif naam == "koker":
            self.onderdelen = [
                nieuw_onderdeel(type="SHS_warm", profiel="SHS 200x10"),
                nieuw_onderdeel(type="Plaat", b=300, t=15,
                                plaatsing="Onder", ref="1"),
            ]
        elif naam == "hoeken":
            self.onderdelen = [
                nieuw_onderdeel(type="Eigen_L", h=100, b=100, t=10,
                                orientatie="Spiegel horizontaal"),
                nieuw_onderdeel(type="Eigen_L", h=100, b=100, t=10,
                                orientatie="Basis", plaatsing="Rechts tegen"),
            ]
        else:
            self.onderdelen = [
                nieuw_onderdeel(type="UNP", profiel="UNP 200", orientatie="Open links"),
                nieuw_onderdeel(type="UNP", profiel="UNP 200", orientatie="Open rechts",
                                plaatsing="Rechts tegen"),
            ]
        self._teken_onderdelen()
        self._plan_berekening()

    def _plan_berekening(self):
        if self._timer is not None:
            self.after_cancel(self._timer)
        self._timer = self.after(120, self._bereken)

    @staticmethod
    def _format(waarde):
        tekst = "{:,.3f}".format(waarde)
        return tekst.replace(",", "X").replace(".", ",").replace("X", ".")

    def _bereken(self):
        self._timer = None
        try:
            self.resultaat = dw.bouw_doorsnede(self.onderdelen)
        except (TypeError, ValueError, ZeroDivisionError) as fout:
            self.resultaat = None
            self.tekening.delete("all")
            self.legenda.set("")
            self.waardes.delete(*self.waardes.get_children())
            self.status.set("Controleer de invoer: %s" % fout)
            return

        eig = self.resultaat["eig"]
        rijen = (
            ("A — oppervlakte", eig["A"] / 100, "cm²"),
            ("h — hoogte", eig["h"], "mm"),
            ("b — breedte", eig["b"], "mm"),
            ("yc — zwaartepunt vanaf links", eig["yc"], "mm"),
            ("zc — zwaartepunt vanaf onder", eig["zc"], "mm"),
            ("Iy — horizontale zwaartepuntsas", eig["Iy"] / 1e4, "cm⁴"),
            ("Iz — verticale zwaartepuntsas", eig["Iz"] / 1e4, "cm⁴"),
            ("Iyz — producttraagheidsmoment", eig["Iyz"] / 1e4, "cm⁴"),
            ("Wy boven", eig["Wel_boven"] / 1e3, "cm³"),
            ("Wy onder", eig["Wel_onder"] / 1e3, "cm³"),
            ("Wz links", eig["Wel_links"] / 1e3, "cm³"),
            ("Wz rechts", eig["Wel_rechts"] / 1e3, "cm³"),
            ("ry — traagheidsstraal", eig["ry"], "mm"),
            ("rz — traagheidsstraal", eig["rz"], "mm"),
            ("Massa per meter", eig["massa"], "kg/m"),
            ("Eigengewicht per meter", eig["eigengewicht"], "kN/m"),
        )
        self.waardes.delete(*self.waardes.get_children())
        for naam, waarde, eenheid in rijen:
            self.waardes.insert(
                "", "end", values=(naam, self._format(waarde), eenheid))
        self.legenda.set("\n".join(
            "%d. %s — %s — A = %s cm²" % (
                i + 1, deel["naam"], deel["materiaal"],
                self._format(deel["A"] / 100))
            for i, deel in enumerate(self.resultaat["delen"])))
        self.status.set("Bijgewerkt.")
        self._teken()

    def _teken(self):
        if not self.resultaat:
            return
        canvas = self.tekening
        canvas.delete("all")
        breedte = max(canvas.winfo_width(), 360)
        hoogte = max(canvas.winfo_height(), 280)
        eig = self.resultaat["eig"]
        marge = 48
        schaal = min((breedte - 2 * marge) / eig["b"],
                     (hoogte - 2 * marge) / eig["h"])
        x0 = (breedte - eig["b"] * schaal) / 2
        y0 = (hoogte + eig["h"] * schaal) / 2
        x = lambda y: x0 + y * schaal
        y = lambda z: y0 - z * schaal

        for index, deel in enumerate(self.resultaat["delen"]):
            kleur = KLEUREN[index % len(KLEUREN)]
            for teken, punten in deel["polys"]:
                coords = [coord for punt in punten for coord in (x(punt[0]), y(punt[1]))]
                canvas.create_polygon(
                    coords, fill=kleur if teken > 0 else "white",
                    outline="#1d2933", width=1, joinstyle="round")
        canvas.create_text(
            breedte / 2, hoogte - 10,
            text="b = %s mm" % self._format(eig["b"]), fill="#263746")
        canvas.create_text(
            breedte - 8, hoogte / 2, anchor="e",
            text="h = %s mm" % self._format(eig["h"]), fill="#263746")


if __name__ == "__main__":
    DoorsnedeApp().mainloop()
