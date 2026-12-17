# Release-Tests v0.6.1

**Fehlerbehebung #15:** Mit eingeschaltetem Spezial-Design waren nach einem Neuaufbau des Displays
(Neustart, Speichern auf der Webseite, Motivwechsel) Texte verstümmelt, z. B. „Mod 1ÿ.“ statt
„Modus“. Ursache: Die Deko-Befehle kamen schneller, als das Display sie abarbeiten konnte, sein
Eingangspuffer lief über und Bytes gingen verloren.

- Die Deko wird jetzt in kleinen Blöcken gesendet. Vor jedem Block wartet das Panel, bis das Display
  alles Vorherige ausgeführt hat (Rückfrage `get dp`), auch die Texte eines Neuaufbaus.
- Sicherheitsnetz: Sobald die Deko fertig gezeichnet ist, werden alle Texte einmal neu gesendet.
- Der Aufbau der Deko kann dadurch etwas länger dauern (geschätzt bis etwa 5 Sekunden).
- Das **TFT bleibt unverändert**.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T061-01](#t061-01) | Deko einschalten: alle Texte sauber | P1 |
| [T061-02](#t061-02) | Neustart mit Deko: alle Texte sauber | P1 |
| [T061-03](#t061-03) | Tasten während des Deko-Aufbaus | P1 |
| [T061-04](#t061-04) | Motivwechsel groß ↔ klein | P2 |
| [T061-05](#t061-05) | Dauer des Deko-Aufbaus | P3 |

---

### T061-01
**Deko einschalten: alle Texte sauber** · P1

1. Webseite → *Anzeige* → „Spezial-Design“ = **aus**, speichern.
2. „Jahreszeiten und Feste“, speichern.
3. Dreimal hintereinander ohne Änderung speichern.

**Erwartet:** Nach jedem Schritt sind alle Texte und Beschriftungen vollständig und richtig
(„Modus“, Modus-Name, „Ladelimit“, Limit, Fahrzeugname, kWh- bzw. %-Wert, Leistungen). Die Deko
erscheint vollständig.

### T061-02
**Neustart mit Deko: alle Texte sauber** · P1

1. Mit eingeschaltetem Spezial-Design das Panel fünfmal neu starten (Webseite → *Neustart*, einmal
   auch durch Strom aus/an).
2. Nach jedem Start warten, bis die Deko vollständig ist.

**Erwartet:** Nach jedem Start sind alle Texte vollständig und richtig, keine fremden Zeichen
(ÿ, Zahlenreste, Kommas).

### T061-03
**Tasten während des Deko-Aufbaus** · P1

1. Panel neu starten. Sobald die Werte erscheinen, mehrmals Modus und Ladelimit wechseln, während
   sich die Deko noch aufbaut.

**Erwartet:** Die Tasten reagieren wie bisher, Modus und Ladelimit werden richtig angezeigt, auch
nachdem die Deko fertig ist.

### T061-04
**Motivwechsel groß ↔ klein** · P2

1. `http://<Panel>/saison?motiv=advent4` (großes Motiv), warten bis fertig.
2. `…/saison?motiv=martin` (kleines Motiv), dann `…/saison?motiv=erntedank`, dann `…/saison?motiv=`.

**Erwartet:** Jedes Motiv erscheint vollständig, vom vorigen bleibt nichts übrig, alle Texte bleiben
sauber.

### T061-05
**Dauer des Deko-Aufbaus** · P3

1. Nach einem Neustart die Zeit vom Erscheinen der Werte bis zur vollständigen Deko schätzen.

**Erwartet:** höchstens etwa 6 Sekunden. Bitte die beobachtete Zeit notieren.
