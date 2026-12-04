# Release-Tests v0.5.1

Neu in 0.5.1: **Nachkommastelle bei der Leistung einstellbar.** Webseite → *Anzeige* →
„Leistung mit Nachkommastelle“, **Standard: an** (wie bis 0.4.2: „4,2 kW“). Ausgeschaltet zeigen
PV- und Ladeleistung ganze kW („4 kW“), unter 1 kW mit einer Nachkommastelle („0,4 kW“), wie in
0.5.0. Gilt für Display und Webseite. Die geladene Energie beim kWh-Limit (#6) bleibt unverändert
(ganze kWh, unter 1 kWh mit Nachkommastelle).

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T051-01](#t051-01) | Standard: Leistung mit Nachkommastelle | P1 |
| [T051-02](#t051-02) | Nachkommastelle abschalten | P2 |

---

### T051-01
**Standard: Leistung mit Nachkommastelle** · P1

1. Nach dem Update auf 0.5.1 Display und Webseite (Status, *Anzeige*) ansehen.

**Erwartet:** Haken „Leistung mit Nachkommastelle“ ist gesetzt. PV- und Ladeleistung mit einer
Nachkommastelle („4,2 kW“, ohne Erzeugung „0,0 kW“), auf Display und Webseite gleich.

### T051-02
**Nachkommastelle abschalten** · P2

1. Haken entfernen, speichern. 2. Display und Webseite ansehen, auch bei unter 1 kW.
3. Panel neu starten. 4. Haken wieder setzen, speichern.

**Erwartet:** 2. Ganze kW („4 kW“, kaufmännisch gerundet), unter 1 kW eine Nachkommastelle
(„0,4 kW“), ohne Erzeugung „0 kW“; nach spätestens einer Abfrage (~2 s) auf dem Display.
3. Einstellung bleibt erhalten. 4. Wieder „4,2 kW“.
