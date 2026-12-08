# Samengestelde stalen ligger (NEN-EN 1993-1-1)

## Online app

De publieke webapp is beschikbaar via GitHub Pages: https://wubbevanderveen2008-cmd.github.io/samengestelde_ligger/

Toetst een samengestelde stalen ligger, bijvoorbeeld een koker met een plaat eronder, een HEA met
een lamel, of twee UNP's met platen. De invoer staat in Excel en het rapport komt ook in Excel.

## Starten
- **Website (aanbevolen):** dubbelklik op **`Start_website.bat`** (of voer `python server.py` uit). De browser opent dan
  `http://localhost:5000`. Sluit het zwarte venster om de website te stoppen.
- Desktop-app met Excel als invoer: dubbelklik op **`Start_app.bat`**, of voer `python app.py` uit in VS Code.
- Zonder GUI: `python bereken.py Invoer_samengestelde_ligger.xlsx`
- Eenmalig nodig: `python -m pip install openpyxl numpy matplotlib`

## Werkwijze
1. **Nieuw invoerbestand**: dit maakt een Excel-bestand met de bladen *Invoer*, *Profielen* en *Toelichting*.
2. Vul de **gele cellen** op het blad *Invoer* in en sla het bestand op:
   - normen: gevolgklasse, belastingcategorie (psi), gamma_M
   - ligger: systeem, overspanning, kip (kiplengte, C1/C2/C3, aangrijpingspunt, kipkromme)
   - belastingen: q_G, q_Q, puntlasten (eigen gewicht gaat automatisch)
   - doorbuigingseisen, zeeg
   - doorsnede-onderdelen: type, profiel (keuzelijst), oriëntatie, plaatsing, staalsoort, las
3. **Bereken**: dit maakt `Rapport_<naam>.xlsx` met samenvatting, doorsnede-eigenschappen,
   classificatie, krachtsverloop (grafieken) en alle tussenstappen.

## Profielen
IPE, HEA, HEB, HEM, UNP, SHS/RHS (warm EN 10210 en koud EN 10219), CHS, platen,
gelaste I-profielen en gelaste kokers. Eigenschappen worden exact uit de geometrie berekend
(zie `test_kern.py` voor de vergelijking met het tabellenboek).

## Plaatsing van onderdelen
- `Stapel`: onder het vorige stapel-onderdeel (van boven naar onder), horizontaal gecentreerd + dy
- `Onder` / `Boven op` / `Links tegen` / `Rechts tegen`: tegen het onderdeel met *Ref.nr*
- `Handmatig`: het midden van het onderdeel komt op (dy, dz) t.o.v. de bovenkant-midden van onderdeel 1

## Toetsingen
| Toets | Artikel |
|---|---|
| Combinaties 6.10a/6.10b, CC1–CC3, psi0 | NEN-EN 1990 + NB |
| Classificatie per plaatveld | NEN-EN 1993-1-1 tabel 5.2 |
| Buiging (Mpl / Mel, gemengde staalsoorten) | 6.2.5 |
| Dwarskracht, plooi door afschuiving | 6.2.6, NEN-EN 1993-1-5 5.1 |
| Buiging + dwarskracht | 6.2.8 |
| Kip (Mcr mono-symmetrisch, chi_LT,mod) | 6.3.2.3 + NCCI SN003 |
| Hoeklassen tussen onderdelen (schuifstroom) | NEN-EN 1993-1-8 4.5.3.3 |
| Doorbuiging u_max / u_bij | NEN-EN 1990 NB A1.4 |

Alle normwaarden staan centraal in `normen.py`.

## Beperkingen
Klasse 4 wordt gesignaleerd maar niet doorgerekend. De app rekent niet met normaalkracht,
scheve buiging, torsiebelasting, lijfplooi onder puntlasten, patroonbelasting, trillingen of brand.
It is de som van de losse onderdelen (conservatief), en Iw = 0 als er een koker of buis in de doorsnede zit.

