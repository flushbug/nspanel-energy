# Release-Tests v0.4.2

Fehlerbehebung zu 0.4.1:

- **#4:** Einstellige Ladelimits (z. B. 5 kWh) und „voll“ (0 kWh) wurden mit führendem Leerzeichen an
  evcc geschickt (`limitenergy/ 5`), evcc lehnte sie mit HTTP 400 ab. Jetzt ohne Leerzeichen; auch die
  Anzeige am Panel und die Zeile „Letzte Taste“ sind betroffen gewesen.
- Ungültige Ladelimit-Stufen auf der Webseite: Die Seite sagt jetzt nach dem Speichern, dass sie
  ignoriert wurden, und zeigt die geltenden Stufen. Text wie „abc“ zählt nicht mehr als 0 kWh.
- Das Feld für die automatische Installation hat einen neuen Namen. Ein Browser-Tab, der noch von 0.4.0
  offen ist (dort war der Haken voreingestellt), kann die automatische Installation beim Speichern
  nicht mehr einschalten.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T042-01](#t042-01) | Ladelimit 5 kWh und „voll“ | P1 |
| [T042-02](#t042-02) | Hinweis bei ungültigen Stufen | P3 |
| [T042-03](#t042-03) | Alter Browser-Tab schaltet Auto-Installation nicht ein | P3 |

Nachtest aus #3: [T040-03](release-0.4.0.md#t040-03), [RT-09](regression.md#rt-09). Mit dem Release
0.4.2 ist außerdem [T041-02](release-0.4.1.md#t041-02) durchführbar (Panel auf 0.4.1, automatische
Installation aus).

---

### T042-01
**Ladelimit 5 kWh und „voll“** · P1

Vorbedingung: Fahrzeug ohne Ladestand angesteckt (z. B. Corsa), kWh-Stufen `5,10,20,30,40,0`.
1. Ladelimit-Taste drücken, bis 5 kWh erscheint. 2. Weiter drücken bis „voll“.

**Erwartet:** 1. Panel zeigt „5 kWh“ (ohne Lücke), evcc `limitEnergy: 5`, Webseite „Letzter Befehl an
evcc“: `limitenergy/5: HTTP 200`. 2. Panel „voll“, evcc `limitEnergy: 0`, Befehl `limitenergy/0: HTTP 200`.
Das Panel springt nach 5 s nicht auf einen anderen Wert zurück.

### T042-02
**Hinweis bei ungültigen Stufen** · P3

1. Webseite → *Anzeige*: %-Stufen `abc`, speichern. 2. kWh-Stufen `10,abc,20`, speichern.
3. Ursprüngliche Stufen wiederherstellen.

**Erwartet:** 1. Meldung „Ungültige Ladelimit-Stufen wurden ignoriert“ mit den geltenden Stufen, die
%-Stufen bleiben unverändert. 2. Gleiche Meldung, kWh-Stufen sind `10,20` (keine 0 durch „abc“).
3. Meldung nur „Die Einstellungen sind aktiv.“

### T042-03
**Alter Browser-Tab schaltet Auto-Installation nicht ein** · P3

Vorbedingung: Webseite des Panels **vor** dem Update auf 0.4.2 in einem Tab geöffnet, automatische
Installation aus.
1. Nach dem Update in diesem alten Tab (nicht neu laden) den Haken „automatisch installieren“ setzen
   und speichern – das simuliert den alten, voreingestellten Haken.
2. Webseite neu laden → *Updates*.

**Erwartet:** Zeile *Installation* „nur per Knopf“; der Haken ist aus. Eingeschaltet wird nur über
die neu geladene Seite. (Sonstige Werte aus dem alten
Tab werden wie gewohnt übernommen.)
