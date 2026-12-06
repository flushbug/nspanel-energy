# Release-Tests v0.5.0

Neu in 0.5.0:

- **Fortschritt beim kWh-Limit (#6):** Bei Fahrzeugen ohne Ladestand mit gesetztem Ladelimit in kWh
  zeigt die rechte Spalte einen grünen Balken (geladene Energie ÷ Limit, evcc `chargedEnergy` /
  `limitEnergy`) und darunter die geladene Energie, abgerundet („3 kWh“, unter 1 kWh „0,6 kWh“).
  Ohne Limit („voll“) bleibt die Spalte leer wie bisher. (Ab 0.5.2 mit einer Nachkommastelle
  „3,2 kWh“, bei „voll“ nur die geladene Energie, siehe [release-0.5.2.md](release-0.5.2.md).)
- **Ganze kW:** PV- und Ladeleistung ohne Nachkommastelle („4 kW“), unter 1 kW mit einer („0,4 kW“).
  Gilt auch auf der Webseite. (Ab 0.5.1 nur noch, wenn „Leistung mit Nachkommastelle“ aus ist,
  siehe [release-0.5.1.md](release-0.5.1.md).)
- Webseite: „Letzte Taste“ zeigt bei „voll“ jetzt „voll“ statt „0 kWh“; Statuszeile *Ladelimit* ohne
  Leerzeichen vor einstelligen Werten, mit geladener Energie.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T050-01](#t050-01) | Fortschritt beim Laden mit kWh-Limit | P1 |
| [T050-02](#t050-02) | Spalte verschwindet ohne Limit und beim Abstecken | P2 |
| [T050-03](#t050-03) | Leistung in ganzen kW | P2 |
| [T050-04](#t050-04) | Webseite: Letzte Taste und Ladelimit | P3 |

---

### T050-01
**Fortschritt beim Laden mit kWh-Limit** · P1

Vorbedingung: Fahrzeug ohne Ladestand angesteckt (Corsa oder Q4), Laden möglich.
1. Rechte Taste bis 5 kWh (oder 10 kWh), Modus Sofort.
2. Während des Ladens mehrmals ansehen und mit evcc vergleichen (geladene Energie der Sitzung).
3. Bis zum Erreichen des Limits laden lassen.

**Erwartet:** 1. Rechts erscheint die Akku-Spalte mit Auto-Symbol, Text „0 kWh“ bzw. „0,x kWh“,
Balken leer. 2. Grüner Balken wächst im Verhältnis geladen ÷ Limit (bei 5 kWh: halb voll bei
2,5 kWh); Text unter 1 kWh mit Nachkommastelle, darüber ganze kWh, abgerundet, passt zu evcc.
Nichts abgeschnitten („0,9 kWh“ vollständig). 3. Bei Erreichen Balken voll, Text = Limit, evcc
beendet das Laden.

### T050-02
**Spalte verschwindet ohne Limit und beim Abstecken** · P2

1. Während T050-01 rechte Taste bis „voll“.
2. Erneut ein kWh-Limit setzen, dann Fahrzeug abstecken.
3. Fahrzeug mit Ladestand (falls vorhanden) anstecken.

**Erwartet:** 1. Spalte verschwindet vollständig (keine Reste des Textes links neben der Spalte).
2. Nach dem Abstecken Spalte, Name und Limit weg, keine Reste. 3. Normale Akku-Spalte mit %
(nicht durchführbar ohne Fahrzeug mit Ladestand → ⏸).

### T050-03
**Leistung in ganzen kW** · P2

1. PV- und Ladeleistung ansehen, mit evcc vergleichen (auch bei schwacher PV unter 1 kW, z. B.
   morgens oder abends). 2. Webseite → Status.

**Erwartet:** Ab 1 kW ganze Zahl („4 kW“, kaufmännisch gerundet), darunter eine Nachkommastelle
(„0,4 kW“), ohne Erzeugung „0 kW“. Die Webseite zeigt dieselben Werte.

### T050-04
**Webseite: Letzte Taste und Ladelimit** · P3

1. Fahrzeug ohne Ladestand, rechte Taste bis 5 kWh, dann bis „voll“; jeweils Webseite → Status.

**Erwartet:** Bei 5 kWh: *Ladelimit* „5 kWh, geladen … kWh“ (kein Leerzeichen vor der 5),
*Letzte Taste* „… -> 5 kWh“. Bei voll: *Ladelimit* „keins (voll)“, *Letzte Taste* „… -> voll“.
