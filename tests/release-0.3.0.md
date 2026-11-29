# Release-Tests v0.3.0

Neu in 0.3.0: Die Webseite zeigt, ob das **Display-TFT** im neuesten Release vom TFT auf dem
Display abweicht, und installiert es auf Knopfdruck **direkt von GitHub**. Das TFT wird nie
automatisch installiert.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T030-01](#t030-01) | TFT-Stand nach dem Update auf 0.3.0 | P1 |
| [T030-02](#t030-02) | TFT von GitHub installieren | P1 |
| [T030-03](#t030-03) | TFT-Stand „aktuell“ bleibt nach Neustart | P1 |
| [T030-04](#t030-04) | Kein automatisches TFT-Update | P2 |
| [T030-05](#t030-05) | TFT-Upload über den Browser wird erkannt | P2 |
| [T030-06](#t030-06) | Doppelter Start wird verhindert | P3 |

---

### T030-01
**TFT-Stand nach dem Update auf 0.3.0** · P1

Vorbedingung: Firmware 0.3.0 installiert (z. B. durch T020-02); das TFT wurde vor 0.3.0 eingespielt.
1. Webseite öffnen, Bereich *Updates* ansehen (ggf. vorher *Jetzt prüfen*).

**Erwartet:** Zeile *Display-TFT* = „Stand unbekannt“, darunter der Knopf
*TFT von GitHub installieren*. Das Display wurde durch das Firmware-Update **nicht** neu bespielt.

### T030-02
**TFT von GitHub installieren** · P1

1. *TFT von GitHub installieren* klicken.
2. Die Sicherheitsabfrage („Das Display bleibt … 1–3 Minuten dunkel“) bestätigen.
3. Startseite beobachten (lädt alle 3 Sekunden neu) und das Display beobachten.

**Erwartet:** Nach Schritt 2 Meldung „Display-TFT wird installiert“, danach auf der Startseite
*Display-TFT* „wird übertragen: x %“ mit steigendem Wert. Das Display ist währenddessen dunkel bzw.
zeigt den Übertragungsfortschritt des Displays. Nach 1–3 Minuten startet das Display neu und zeigt die
normale Anzeige in der neuen Schrift. Auf der Webseite: *Display-TFT* „aktuell“,
*TFT-Status* „TFT installed“. Tasten und Werte funktionieren wie vorher (Kurzcheck RT-02, RT-08).

### T030-03
**TFT-Stand „aktuell“ bleibt nach Neustart** · P1

1. Panel stromlos machen und wieder einschalten (oder *Gerät → Neustart*).
2. Webseite öffnen, *Jetzt prüfen* klicken, Startseite nach ein paar Sekunden neu laden.

**Erwartet:** *Display-TFT* = „aktuell“, kein Installationsknopf.

### T030-04
**Kein automatisches TFT-Update** · P2

1. Während des Normalbetriebs (z. B. im Dauertest RT-17) darauf achten, ob das Display von selbst
   dunkel wird und neu startet.

**Erwartet:** Das TFT wird nie ohne Knopfdruck übertragen. Beim nächsten automatischen
Firmware-Update (künftiges Release) bleibt das Display bespielt; ein neues TFT wird nur auf
der Webseite als „neues TFT verfügbar“ angeboten.

### T030-05
**TFT-Upload über den Browser wird erkannt** · P2

Vorbedingung: `nspanel-garage.tft` aus dem
[Release v0.3.0](https://github.com/flushbug/nspanel-energy/releases/tag/v0.3.0) heruntergeladen.
1. Auf der Webseite unter *Display-TFT hochladen* die Datei wählen, *TFT hochladen*.
2. Nach dem Neustart des Displays die Webseite neu laden, ggf. *Jetzt prüfen*.

**Erwartet:** Upload mit Fortschrittsbalken, Meldung „TFT übertragen – das Display startet neu.“
Danach *Display-TFT* = „aktuell“ (die Prüfsumme wird auch beim Upload über den Browser erkannt).

### T030-06
**Doppelter Start wird verhindert** · P3

Zusammen mit T030-02 durchführen: Der Knopf erscheint nur, solange das TFT nicht aktuell ist.

1. *TFT von GitHub installieren* klicken und bestätigen.
2. Sofort im Browser zurückgehen und den Knopf erneut klicken (bzw. in einem zweiten Tab).

**Erwartet:** Der zweite Versuch meldet „Läuft bereits“; die laufende Übertragung wird normal
abgeschlossen.
