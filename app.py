"""
App: Samengestelde stalen ligger (NEN-EN 1993-1-1).
Start met:  python app.py
"""
import os
import sys
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import bereken
import excel_invoer
import tekening

MAP = os.path.dirname(os.path.abspath(__file__))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Samengestelde stalen ligger - NEN-EN 1993-1-1")
        self.geometry("1280x820")
        self.invoer = tk.StringVar(value=os.path.join(MAP, bereken.STANDAARD))
        self.rapport = None
        self.canvassen = []

        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Invoerbestand (Excel):").pack(side="left")
        ttk.Entry(top, textvariable=self.invoer, width=80).pack(side="left", padx=4)
        ttk.Button(top, text="Kies...", command=self.kies).pack(side="left")

        knoppen = ttk.Frame(self, padding=(8, 0))
        knoppen.pack(fill="x")
        for tekst, cmd in (("1. Nieuw invoerbestand", self.nieuw),
                           ("2. Open invoer in Excel", self.open_invoer),
                           ("3. Bereken + maak rapport", self.reken),
                           ("4. Open rapport", self.open_rapport)):
            ttk.Button(knoppen, text=tekst, command=cmd).pack(side="left", padx=3, pady=4)

        self.status = tk.StringVar(value="Maak of kies een invoerbestand, vul het in Excel in, "
                                         "sla op en klik op 'Bereken'.")
        ttk.Label(self, textvariable=self.status, foreground="#1F4E78",
                  font=("Segoe UI", 10, "bold"), padding=(8, 2)).pack(fill="x")

        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, padx=8, pady=8)
        links = ttk.Frame(body)
        rechts = ttk.Notebook(body)
        body.add(links, weight=1)
        body.add(rechts, weight=2)

        kol = ("toets", "uc", "res")
        self.tabel = ttk.Treeview(links, columns=kol, show="headings", height=18)
        for k, t, w in (("toets", "Toets", 330), ("uc", "U.C.", 70), ("res", "Resultaat", 80)):
            self.tabel.heading(k, text=t)
            self.tabel.column(k, width=w, anchor="w" if k == "toets" else "center")
        self.tabel.tag_configure("ok", background="#C6EFCE")
        self.tabel.tag_configure("nok", background="#FFC7CE")
        self.tabel.pack(fill="both", expand=True)
        self.meld = tk.Text(links, height=10, wrap="word", fg="#9C0006")
        self.meld.pack(fill="x", pady=(6, 0))

        self.tab_ds = ttk.Frame(rechts)
        self.tab_kr = ttk.Frame(rechts)
        rechts.add(self.tab_ds, text="Doorsnede")
        rechts.add(self.tab_kr, text="Krachtsverloop")

    # ---------------------------------------------------------------- acties
    def kies(self):
        p = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx")], initialdir=MAP)
        if p:
            self.invoer.set(p)

    def nieuw(self):
        p = filedialog.asksaveasfilename(defaultextension=".xlsx", initialdir=MAP,
                                         initialfile="Invoer_nieuwe_ligger.xlsx",
                                         filetypes=[("Excel", "*.xlsx")])
        if not p:
            return
        self.status.set("Invoerbestand wordt aangemaakt (profielbibliotheek wordt berekend)...")
        self.update()
        excel_invoer.maak_invoerbestand(p)
        self.invoer.set(p)
        self.status.set("Aangemaakt: %s - open het, vul in, sla op en klik op 'Bereken'." % p)

    def open_invoer(self):
        p = self.invoer.get()
        if not os.path.exists(p):
            if messagebox.askyesno("Niet gevonden", "Bestand bestaat niet. Nu aanmaken?"):
                excel_invoer.maak_invoerbestand(p)
            else:
                return
        os.startfile(p)

    def open_rapport(self):
        if self.rapport and os.path.exists(self.rapport):
            os.startfile(self.rapport)
        else:
            messagebox.showinfo("Rapport", "Nog geen rapport. Klik eerst op 'Bereken'.")

    def reken(self):
        p = self.invoer.get()
        if not os.path.exists(p):
            messagebox.showerror("Fout", "Invoerbestand niet gevonden:\n%s" % p)
            return
        self.status.set("Bezig met rekenen...")
        self.update()
        try:
            R, uit = bereken.draai(p)
        except PermissionError:
            messagebox.showerror("Fout", "Het rapport is nog geopend in Excel. Sluit het en probeer opnieuw.")
            return
        except Exception as e:
            traceback.print_exc()
            messagebox.showerror("Fout in invoer of berekening", str(e))
            self.status.set("Fout: %s" % e)
            return
        self.rapport = uit
        self.toon(R)
        self.status.set("%s  (max U.C. = %.3f)  -  rapport: %s" % (
            "VOLDOET" if R["voldoet"] else "VOLDOET NIET", R["max_uc"], uit))

    def toon(self, R):
        self.tabel.delete(*self.tabel.get_children())
        for t in R["toetsen"]:
            self.tabel.insert("", "end", values=(t["naam"], "%.3f" % t["uc"],
                                                 "OK" if t["ok"] else "NIET OK"),
                              tags=("ok" if t["ok"] else "nok",))
        self.meld.delete("1.0", "end")
        self.meld.insert("end", "\n".join(R["meldingen"]) or "Geen meldingen.")
        for c in self.canvassen:
            c.get_tk_widget().destroy()
        self.canvassen = []
        for tab, fig in ((self.tab_ds, tekening.figuur_doorsnede(R)),
                         (self.tab_kr, tekening.figuur_krachten(R))):
            c = FigureCanvasTkAgg(fig, master=tab)
            c.draw()
            c.get_tk_widget().pack(fill="both", expand=True)
            self.canvassen.append(c)


if __name__ == "__main__":
    os.chdir(MAP)
    App().mainloop()
