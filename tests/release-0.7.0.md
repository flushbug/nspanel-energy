# Release-Tests v0.7.0

**Neu:** Das Spezial-Design zeigt bildschirmfüllende Szenen hinter den Werten. Dafür ist das
**neue TFT** nötig. Mit dem bisherigen TFT läuft die Firmware weiter und zeigt die Deko aus v0.6.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

Motive umschalten: `http://<Panel>/saison?motiv=winter` (danach `valentin`, `fasching`, `fruehling`, `ostern`,
`sommer`, `erntedank`, `herbst`, `halloween`, `martin`, `advent1` bis `advent4`, `weihnachten`, `silvester`).
`?motiv=` ohne Namen schaltet zurück auf den Kalender. Der Aufruf wirkt unabhängig von der Einstellung „Spezial-Design“.

| ID | Titel | Prio |
|---|---|---|
| [T070-01](#t070-01) | Neue Firmware mit altem TFT | P1 |
| [T070-02](#t070-02) | Neues TFT hochladen | P1 |
| [T070-03](#t070-03) | Alle Szenen ansehen | P1 |
| [T070-04](#t070-04) | Werte und Tasten auf einer Szene | P1 |
| [T070-05](#t070-05) | Neustart mit Szene | P1 |
| [T070-06](#t070-06) | Spezial-Design aus und an | P2 |

---

### T070-01
**Neue Firmware mit altem TFT** · P1

1. Nur die Firmware aktualisieren, das TFT nicht.
2. `http://<Panel>/saison` öffnen und das Display ansehen.

Erwartet: „TFT mit Szenen: nein“. Anzeige und Deko wie in v0.6.1, alle Texte sauber. Nach einem Neustart
erscheint die Deko einige Sekunden später als die Werte.

### T070-02
**Neues TFT hochladen** · P1

1. Auf der Webseite unter *Display-TFT hochladen* das neue TFT einspielen, Dauer notieren.

Erwartet: Der Upload läuft durch (bis zu 15 Minuten), das Display startet neu, `/saison` meldet „TFT mit Szenen: ja“.

### T070-03
**Alle Szenen ansehen** · P1

1. Jedes Motiv einmal aufrufen.

Erwartet: Die Szene füllt den Bildschirm, alle Werte sind gut lesbar, einzelne Lichter funkeln.
Bitte auch melden, wenn ein Bild zu dunkel, zu hell oder streifig wirkt.

### T070-04
**Werte und Tasten auf einer Szene** · P1

1. Modus und Ladelimit mehrfach umschalten.
2. Laden starten und beenden, Fahrzeug an- und abstecken.

Erwartet: Es bleiben keine Reste alter Werte stehen. Ohne Fahrzeug ist rechts nur die Szene zu sehen.

### T070-05
**Neustart mit Szene** · P1

1. Panel fünfmal neu starten.

Erwartet: Jedes Mal erscheinen Szene und alle Texte vollständig.

### T070-06
**Spezial-Design aus und an** · P2

1. Webseite → *Anzeige* → „Spezial-Design“ = aus, speichern, danach wieder einschalten.

Erwartet: Aus zeigt den schwarzen Hintergrund, an die Szene des aktuellen Datums.
