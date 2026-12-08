# Doorsnede calculator en samengestelde ligger

## Doorsnede calculator

De Python-desktopapp berekent alleen geometrische doorsnede-eigenschappen. Kies hout C24 met eigen
breedte en hoogte, of staal S235 uit de profielbibliotheek. Je kunt meerdere stalen onderdelen
samenstellen, zoals een koker met plaat of twee hoekprofielen. De doorsnede en de waardes veranderen
direct bij aanpassingen. Dit is geen ligger-, sterkte- of verbindingstoets.

GitHub bewaart de Python-broncode; GitHub Pages kan Python niet uitvoeren. Download of clone de
repository en start de app lokaal.

## Starten
- **Doorsnede calculator:** dubbelklik op **`Start_website.bat`** (of voer `python doorsnede_app.py` uit).
- **Oud Excel-liggerprogramma:** dubbelklik op **`Start_app.bat`**, of voer `python app.py` uit in VS Code.
- Zonder GUI: `python bereken.py Invoer_samengestelde_ligger.xlsx`
- Eenmalig nodig: `python -m pip install openpyxl numpy matplotlib`

## Werkwijze Excel-liggerprogramma
1. **Nieuw invoerbestand**: dit maakt een Excel-bestand met de bladen *Invoer*, *Profielen* en *Toelichting*.
2. Vul de **gele cellen** op het blad *Invoer* in en sla het bestand op:
   - normen: gevolgklasse, belastingcategorie (psi), gamma_M
   - ligger: systeem, overspanning, kip (kiplengte, C1/C2/C3, aangrijpingspunt, kipkromme)
   - belastingen: q_G, q_Q, puntlasten (eigen gewicht gaat automatisch)
   - doorbuigingseisen, zeeg
   - doorsnede-onderdelen: type, profiel (keuzelijst), oriëntatie, plaatsing, staalsoort, las
3. **Bereken**: dit maakt `Rapport_<naam>.xlsx` met samenvatting, doorsnede-eigenschappen,
   classificatie, krachtsverloop (grafieken) en alle tussenstappen.

## Profielen in de doorsnede calculator
IPE, HEA, HEB, HEM, UNP, SHS/RHS (warm EN 10210 en koud EN 10219), CHS, platen,
gelaste I-profielen, gelaste kokers, maatwerk L- en T-profielen en rechthoekige C24-houten balken.
Standaardprofielen gebruiken de maten uit `profielen.py`; maatwerkprofielen gebruiken de ingevulde
afmetingen. Afrondingen en fabricagetoleranties kunnen de werkelijke profielwaardes beïnvloeden.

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

