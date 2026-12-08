"""
Gebruik:
    python bereken.py                  -> maakt Invoer_samengestelde_ligger.xlsx als die nog niet bestaat
    python bereken.py Invoer.xlsx      -> rekent en schrijft Rapport_<naam>.xlsx
"""
import os
import sys

import excel_invoer
import excel_rapport
import toetsing

STANDAARD = "Invoer_samengestelde_ligger.xlsx"


def rapportpad(invoerpad):
    map_, naam = os.path.split(os.path.abspath(invoerpad))
    naam = os.path.splitext(naam)[0].replace("Invoer_", "")
    return os.path.join(map_, "Rapport_%s.xlsx" % naam)


def draai(invoerpad):
    inv = excel_invoer.lees_invoer(invoerpad)
    R = toetsing.bereken(inv)
    uit = excel_rapport.schrijf_rapport(R, rapportpad(invoerpad))
    return R, uit


def main():
    if len(sys.argv) < 2:
        if not os.path.exists(STANDAARD):
            excel_invoer.maak_invoerbestand(STANDAARD)
            print("Invoerbestand aangemaakt: %s - vul het in en draai opnieuw." % STANDAARD)
            return
        pad = STANDAARD
    else:
        pad = sys.argv[1]
    R, uit = draai(pad)
    print("Doorsnede: %s" % " + ".join(d.vorm.naam for d in R["delen"]))
    for t in R["toetsen"]:
        print("  %-55s UC = %6.3f  %s" % (t["naam"], t["uc"], "OK" if t["ok"] else "NIET OK"))
    for m in R["meldingen"]:
        print("  ! " + m)
    print("Conclusie: %s (max U.C. = %.3f)" % ("VOLDOET" if R["voldoet"] else "VOLDOET NIET",
                                                R["max_uc"]))
    print("Rapport: %s" % uit)


if __name__ == "__main__":
    main()
