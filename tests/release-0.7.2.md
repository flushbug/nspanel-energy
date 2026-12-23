# Release-Tests v0.7.2

**Fehlerbehebung (#20):** In mehreren Szenen des Spezial-Designs lagen helle Bildteile direkt hinter dem
kWh-Wert beim Auto oder hinter langen Fahrzeugnamen, zum Beispiel die Kirche im Advent, eine Tanne im
Winter und Fenster an Silvester. Die Bilder sind korrigiert. Dafür ist das **neue TFT** nötig.

**Fehlerbehebung:** Nach einem TFT-Update leuchtete das Display mit voller Helligkeit statt mit der
eingestellten. Die Firmware setzt die Helligkeit jetzt nach jedem Neustart des Displays neu.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T072-01](#t072-01) | kWh-Wert vor den Szenen | P2 |
| [T072-02](#t072-02) | Helligkeit nach dem TFT-Update | P2 |

---

### T072-01
**kWh-Wert vor den Szenen** · P2

Voraussetzung: Firmware und TFT 0.7.2, Fahrzeug ohne Ladestand in evcc.

1. Laden starten, sodass rechts unter dem Auto ein kWh-Wert steht.
2. `http://<Panel>/saison?motiv=advent2` öffnen, danach `winter`, `weihnachten`, `erntedank` und `silvester`.
3. Mit `?motiv=` ohne Namen zurück auf den Kalender schalten.

Erwartet: Alle Ziffern sind in jedem Motiv gut lesbar, auch die erste.

### T072-02
**Helligkeit nach dem TFT-Update** · P2

Voraussetzung: Firmware 0.7.2 ist installiert, die Helligkeit steht deutlich unter 100 %, z. B. auf 20 %.

1. TFT 0.7.2 installieren und warten, bis die Anzeige wieder da ist.

Erwartet: Das Display ist so hell wie vor dem Update, nicht heller.
