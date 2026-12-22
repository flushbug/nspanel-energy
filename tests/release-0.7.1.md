# Release-Tests v0.7.1

**Fehlerbehebung:** Ab 20 kW war die Anzeige abgeschnitten („20,0 k“ statt „20,0 kW“), ebenso große
kWh-Werte beim Auto („44,4 kW“ statt „44,4 kWh“). Ab 20 kW bzw. 20 kWh entfällt jetzt die
Nachkommastelle. Darunter bleibt alles wie bisher. Das **TFT bleibt unverändert** (Stand v0.7.0).

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T071-01](#t071-01) | Leistung ab 20 kW | P1 |
| [T071-02](#t071-02) | Geladene Energie ab 20 kWh | P2 |

---

### T071-01
**Leistung ab 20 kW** · P1

1. PV-Leistung oder Ladeleistung über 20 kW ansehen (nur möglich, wenn die Anlage das erreicht).

Erwartet: ganze Zahl mit vollständiger Einheit, z. B. „22 kW“. Unter 20 kW weiter mit Nachkommastelle, z. B. „19,9 kW“.

### T071-02
**Geladene Energie ab 20 kWh** · P2

1. Fahrzeug ohne Ladestand in evcc mehr als 20 kWh laden und die rechte Spalte ansehen.

Erwartet: ganze Zahl mit vollständiger Einheit, z. B. „44 kWh“, abgerundet.
