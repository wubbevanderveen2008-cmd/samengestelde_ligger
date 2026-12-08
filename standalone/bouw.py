"""Bouwt de losse website: pagina.html + engine.js -> één HTML-bestand.

python standalone/bouw.py [pad_voor_online_versie]
  - Samengestelde_ligger.html  : dubbelklikken, werkt zonder Python/internet
  - (optioneel) online-versie zonder <!doctype>-omhulsel
"""
import os
import sys

MAP = os.path.dirname(os.path.abspath(__file__))
pagina = open(os.path.join(MAP, "pagina.html"), encoding="utf-8").read()
engine = open(os.path.join(MAP, "engine.js"), encoding="utf-8").read()
inhoud = pagina.replace("/*ENGINE*/", engine)

lokaal = ('<!doctype html>\n<html lang="nl">\n<head>\n<meta charset="utf-8">\n'
          '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
          '</head>\n<body>\n' + inhoud + '\n</body>\n</html>\n')
uit = os.path.join(os.path.dirname(MAP), "Samengestelde_ligger.html")
open(uit, "w", encoding="utf-8").write(lokaal)
print("Lokaal bestand:", uit)
if len(sys.argv) > 1:
    open(sys.argv[1], "w", encoding="utf-8").write(inhoud)
    print("Online versie:", sys.argv[1])
