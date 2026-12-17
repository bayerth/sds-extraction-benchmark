# Abschnitt 09 · Abgleich der gespeicherten Antworten

Entwicklungsdaten vom 8. Dezember, ausgewertet am 10. Dezember 2026. Visueller Abgleich mit Abamectin S. 6–7 und WD-40 S. 9, jeweils mit der zusätzlichen v3-r5-GT und den gespeicherten Antworten aus dem Lauf ohne erzwungene JSON-Struktur. Die geteilten Abschnittsschemas sind v3-r4. Jede Tabellenzeile entspricht einer gedruckten Eigenschaftsangabe. Wiederholte Angaben zählen einzeln, identische Kopien derselben Zeile geben keine zusätzliche Deckung. Die gedruckten Negativangaben zählen als Inhalt. Der Abgleich prüft zusätzlich Eigenschaft, Einheit, Vergleichszeichen, Geltungsbereich und Prüfmethode, soweit gedruckt. Die native Paper-Metrik bleibt separat.

## Abamectin

Alle sechs Antworten stammen von Gemma 31B. PyMuPDF und multimodal sind mit Zero-shot, Zero-shot-CoT und Few-shot vertreten. Die folgende Spalte gilt für jede dieser sechs Antworten. Der E4B-Versuch mit PyMuPDF Zero-shot endete mit HTTP 400 (LM Link, peer keepalive timeout) und lieferte keinen auswertbaren Inhalt.

| Quelllabel | GT-Wert | Befund in allen sechs Antworten |
|---|---|---|
| Appearance | liquid | Wert der richtigen Eigenschaft zugeordnet. |
| Color | clear dark blue | Beide Teile unter Color, zwei Einträge. Die GT verbindet die beiden Druckzeilen. |
| Odor | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Odor Threshold | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| pH | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Melting point/freezing point | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Initial boiling point and boiling range | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Flash point | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Evaporation rate | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Flammability (solid, gas) | Not applicable | Wert und zugehörige Phase erhalten, Phase in Notes. |
| Flammability (liquids) | No data available | Wert und zugehörige Phase erhalten, Phase in Notes. |
| Upper explosion limit / Upper flammability limit | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Lower explosion limit / Lower flammability limit | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Vapor pressure | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Relative vapor density | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Relative density | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Density | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Water solubility | No data available | Wert eigenschaftsspezifisch erhalten, äußere Gruppierung variiert. |
| Partition coefficient: n-octanol/water | Not applicable | Wert der richtigen Eigenschaft zugeordnet. |
| Autoignition temperature | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Decomposition temperature | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Viscosity, kinematic | No data available | Wert eigenschaftsspezifisch erhalten, äußere Gruppierung variiert. |
| Explosive properties | Not explosive | Wert der richtigen Eigenschaft zugeordnet. |
| Oxidizing properties | The substance or mixture is not classified as oxidizing. | Wert der richtigen Eigenschaft zugeordnet. |
| Molecular weight | No data available | Wert der richtigen Eigenschaft zugeordnet. |
| Particle size | Not applicable | Wert der richtigen Eigenschaft zugeordnet. |

Die GT bewahrt die gedruckten Zeilenlabels einzeln. Fünf Antworten bündeln alle Eigenschaften in einer unbeschrifteten Feldgruppe. PyMuPDF Zero-shot erhält zusätzlich die Zwischenüberschriften „Solubility(ies)“ und „Viscosity“. Die flachere Struktur erklärt hier Abweichungen beim Pfadvergleich. Es fehlt keine der 26 inhaltlichen Angaben.

## WD-40

P = PyMuPDF, M = multimodal, Z = Zero-shot, C = Zero-shot-CoT, F = Few-shot. **✓** bedeutet, dass Wert und gedruckte Zusätze über die Eigenschaft eindeutig zusammengehören. Das gilt auch für eine Temperatur in Notes oder im selben Text. **–** bedeutet, dass die Angabe fehlt. **Teil** kennzeichnet ausgelassenen Kontext, **Pfad** eine widersprüchliche Zuordnung. Zusätzliche Fehler durch Doppelerfassung stehen unter der Tabelle.

| Quelllabel | Wert und Zusätze der GT | 31B P/Z | 31B P/C | E4B P/Z | E4B P/C | E4B P/F | E4B M/Z | E4B M/C | E4B M/F |
|---|---|---|---|---|---|---|---|---|---|
| 9.1 Physical state | Aerosol. Active substance: liquid. | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Colour | Light brown | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Odour | Characteristic | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Melting point/freezing point | <-66 °C · Active substance · ASTM D 97 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Boiling point or initial boiling point and boiling range | 176 °C · Active substance | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Flammability | Does not apply to aerosols. | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Lower explosion limit | 0,6 Vol-% · Particulars of main substances contained | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Upper explosion limit | 8,0 Vol-% · Particulars of main substances contained | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Flash point | 47 °C · Liquid concentrate | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Auto-ignition temperature | Does not apply to aerosols. | ✓ | ✓ | ✓ | ✓ | – | – | – | – |
| 9.1 Decomposition temperature | There is no information available on this parameter. | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 pH | Mixture is non-soluble (in water). | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Kinematic viscosity | <=20,5 mm2/s · 40°C | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Solubility | Insoluble | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Partition coefficient n-octanol/water (log value) | Does not apply to mixtures. | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ |
| 9.1 Vapour pressure | 9,4 bar · 50°C | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Vapour pressure | 7,2 bar · 20°C | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Density and/or relative density | 0,817 g/ml · Active substance | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.1 Relative vapour density | Does not apply to aerosols. | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | – |
| 9.1 Particle characteristics | Does not apply to aerosols. | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 9.2 Explosives | There is no information available on this parameter. | ✓ | ✓ | – | ✓ | ✓ | – | – | Teil¹ |
| 9.2 Aerosols | <= 300 g/m3 (deflagration density) · Enclosed space ignition test (UN RTDG, Manual of Tests and Criteria, Part III, 31.5) | ✓ | ✓ | Pfad² | Teil³ | ✓ | – | – | Pfad⁴ |
| 9.2 Aerosols | <= 300 s/m3 (time equivalent) · Enclosed space ignition test (UN RTDG, Manual of Tests and Criteria, Part III, 31.5) | ✓ | ✓ | Pfad² | Teil³ | ✓ | – | – | Pfad⁴ |
| 9.2 Aerosols | >= 75 cm · Ignition distance test (UN RTDG, Manual of Tests and Criteria, Part III, 31.4) | ✓ | ✓ | Pfad² | Teil³ | ✓ | – | – | – |
| 9.2 Oxidising liquids | No | ✓ | ✓ | ✓⁵ | ✓ | ✓ | – | – | – |

1. E4B multimodal Few-shot liefert den Hinweis auf fehlende Information in 9.2 nur unter „Other information“. Die Zuordnung zu „Explosives“ ist verloren.
2. E4B PyMuPDF Zero-shot erhält alle drei Prüfungen mit dem Label „Aerosols“ und korrekten Messwerten, nennt als übergeordnetes Feld aber Explosive_Properties. Die eigenständige Explosives-Angabe fehlt. Der Datensatz trägt den Parserstatus „repaired“. Die Aerosolzuordnung ist auch im gespeicherten Antworttext sichtbar.
3. E4B PyMuPDF Zero-shot-CoT erhält Messwerte, Einheiten, Ergebnisbezeichnungen und die richtigen UN-RTDG-Verweise (31.5, 31.5, 31.4). Die ausgeschriebenen Testnamen „Enclosed space ignition test“ und „Ignition distance test“ fehlen.
4. E4B multimodal Few-shot platziert die ersten beiden Aerosolprüfungen samt korrekter Methode und Einheit in 9.1.Explosive_Properties. Der Test zur Zünddistanz fehlt ganz.
5. E4B PyMuPDF Zero-shot liefert „Oxidising liquids: No“ als beschriftete Gruppe auf Abschnittsebene. Die Bindung an die Eigenschaft bleibt lesbar, der 9.2-Pfad fehlt für diese Angabe.

**Weitere Abweichungen je Antwort.** Bei 31B PyMuPDF Z/C stehen die drei Aerosolprüfungen als Texte unter dem richtigen Label. E4B PyMuPDF F bewahrt sie vollständig als drei Zeilen in einem Textfeld. Bei allen acht bleiben Schmelzpunkt mit ASTM D 97 und Wirkstoffbezug, Siedepunkt mit Wirkstoffbezug, Flammpunkt mit Flüssigkonzentrat, beide Explosionsgrenzen mit Stoffbezug sowie Viskosität, beide Dampfdrücke und Dichte an ihre jeweiligen Zusätze gebunden.

Beide E4B-PyMuPDF-Zero-shot-Varianten kopieren viele Angaben auf Abschnittsebene und in beschriftete Gruppen und erzeugen unbelegte Schlüssel 9.3 bis 9.16 (null bzw. leere Angaben). Zero-shot überträgt zusätzlich „Does not apply to aerosols“ auf Relative_Density. Im SDS steht für die Dichte 0,817 g/ml (Wirkstoff), die Einschränkung steht unter anderem bei Relative vapour density. Zero-shot-CoT kopiert die pH-Aussage zusätzlich nach Other_Solubility. Die Originalangaben unter Density bzw. pH bleiben erhalten. Die drei multimodalen E4B-Antworten und beide E4B-PyMuPDF-Zero-shot-Varianten wiederholen „Aerosol“ zusätzlich als Form. Die beiden multimodalen E4B-Zero-shot-Varianten lassen auch die gedruckte Unterteilung 9.1/9.2 weg.

## Kontrolltest und Grenzen

Der lokale Kontrolltest liest ausschließlich Vapor_Pressure-Einträge aus dem gesicherten JSON, normalisiert das Dezimaltrennzeichen und extrahiert bar und °C aus demselben Eintrag. Alle acht WD-40-Antworten enthalten ausschließlich die beiden richtigen Paare. Bei jeder Antwort ergeben Original und umgekehrte Reihenfolge 2/2, vertauschte Temperaturen 0/2 und das Entfernen eines Paares 1/2. Das ist ein gezielter Test der Zuordnung, keine neue Gesamtmetrik. Die Ergebnisse erlauben wegen der zwei Entwicklungs-SDS und der unvollständigen Modellmatrix keinen allgemeinen Modellvergleich.

Die Einzelantworten mit Herkunft und SHA-256, die SDS- und GT-Prüfsummen sowie der separate API-Fehler stehen im [Belegarchiv](evidence.json). Der [Kontrolltest](check_pressure.py) läuft lokal mit Python 3. Die [Quellenauszüge](../abamectin_wd40_r3_redesign_20261208/sources) enthalten die Tabellen in Druckreihenfolge.
