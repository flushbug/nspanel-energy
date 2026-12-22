# NSPanel Garage – Wallbox-Anzeige für evcc

Firmware für das **Sonoff NSPanel EU** (480 × 320, Nextion-Display, zwei Tasten), die Daten
direkt von [evcc](https://evcc.io) holt und den Lademodus dort umschaltet – **ohne Home Assistant**.
Eigene Weboberfläche zur Einrichtung, TFT-Upload aus dem Browser und Updates von GitHub auf Knopfdruck.

![Vorschau: lädt mit Ladestand (Smart) und mit kWh-Limit ohne Ladestand (Sofort)](out/preview_states.png)

- Oben PV-Leistung (gelb), darunter Ladeleistung (grün, grau wenn nicht geladen wird), mit einer
  Nachkommastelle (4,2 kW), ab 20 kW ohne (22 kW). Abschaltbar auf der Webseite: dann ganze kW, unter 1 kW mit einer
  Nachkommastelle (0,4 kW)
- Ladebalken: Ladeleistung im Verhältnis zum einstellbaren Vollausschlag (Standard 22 kW)
- Links Hausakku, rechts Auto-Akku mit Prozentwert; Farbe < 20 % rot, < 50 % gelb, sonst grün
- Auto-Spalte nur, solange evcc einen Ladestand meldet (nicht bei Fahrzeugen ohne Anbindung,
  evcc-Merkmal `Offline`, die immer 0 % melden). Ist bei so einem Fahrzeug ein Ladelimit in kWh
  gesetzt, zeigt die Spalte stattdessen den Fortschritt: grüner Balken = geladene Energie ÷ Limit,
  darunter die geladene Energie (eine Nachkommastelle, ab 20 kWh ohne, abgerundet, z. B. „3,2 kWh“). Bei Ladelimit
  „voll“ steht dort nur die geladene Energie, ohne Akku und Balken. Der Name des angesteckten Autos
  (evcc `vehicleTitle`) steht unter den Phasen-Blitzen
- Hausakku abschaltbar oder automatisch ausgeblendet, wenn evcc keinen meldet
- Phasen-Blitze: gefüllt = aktive Phasen beim Laden
- Unten über jeder Taste, was sie tut: links **Modus**: Aus (grau), Smart (blau), Sofort (rot),
  rechts **Ladelimit** mit dem aktuellen Wert
- **Tasten:** links = nächster Modus (Aus → Smart → Sofort → Aus …), rechts = nächste
  Ladelimit-Stufe, wirkt sofort. Mit Ladestand des Autos ein Limit in % (Standard 50–100 %),
  ohne Ladestand ein Energielimit in kWh (Standard 5/10/20/30/40 kWh/voll). Stufen auf der
  Webseite einstellbar, evcc setzt das Limit beim Abstecken zurück. Tasten auf der Webseite
  tauschbar. Die Relais bleiben aus, keine Touch-Bedienung.
- **Spezial-Design:** Saisonale Deko das ganze Jahr: Winter, Frühling, Sommer, Herbst und die Feste
  Valentinstag, Fasching, Ostern, Erntedank, Halloween, St. Martin, Advent (Kerzen nach
  Adventssonntag), Weihnachten und Silvester. Bewegliche Feiertage berechnet das Panel selbst. Mit dem
  TFT ab v0.7.0 ist jedes Motiv eine bildschirmfüllende Szene hinter den Werten, mit einem älteren TFT
  einfache Deko auf den freien schwarzen Flächen. Nötig ist nur die Uhrzeit aus dem Internet (NTP). Webseite → *Anzeige* → „Spezial-Design“: Jahreszeiten und Feste
  (Standard), nur Feste oder aus. Vorschaubilder: `python tools/scenes.py` → `out/saison/`.
- Der Inhalt nutzt nur die linken 440 px: Der Rahmen des NSPanel EU verdeckt rechts etwa 30–40 px.

## Einrichtung

1. **Firmware flashen** (einmalig, eine der Varianten):
   - seriell: USB-TTL-Adapter (3,3 V) an TX/RX/GND des Panels, GPIO0 beim Einschalten auf GND,
     dann `nspanel-garage-<version>-full.bin` aus den [Releases](https://github.com/flushbug/nspanel-energy/releases)
     an Adresse **0x0** schreiben (z. B. mit dem [ESP Web Flasher](https://espressif.github.io/esptool-js/)
     oder `esptool.py write_flash 0x0 …`).
   - aus einer laufenden ESPHome-Firmware per OTA: `nspanel-garage-<version>-ota.bin`
     (`esphome upload --device <IP> --file …-ota.bin`, mit dem OTA-Passwort der alten Firmware).
2. **WLAN und evcc:** Ohne gespeichertes WLAN öffnet das Panel den Hotspot `NSPanelGarage-XXXX`
   und zeigt die Adresse auf dem Display. Verbinden, Seite öffnen (geht meist von selbst auf),
   WLAN, evcc-Adresse und Ladepunkt eintragen, speichern.
3. **TFT:** auf der Webseite `http://nspanel-garage.local` unter *Display-TFT hochladen* die Datei
   `nspanel-garage.tft` wählen (aus den [Releases](https://github.com/flushbug/nspanel-energy/releases)
   oder [tft/](tft/); dauert bis zu 15 Minuten, das Display startet danach neu).
   Selbst bauen: [HMI-SETUP.md](HMI-SETUP.md).

Die **Weboberfläche** zeigt den Status und hat Einstellungen für WLAN, evcc (Adresse, Ladepunkt,
Login oder API-Key), Helligkeit, Display-Timeout, Modi und Beschriftungen, Admin-Passwort,
Ladelimit-Stufen, Firmware-Update und TFT-Upload.

**In ein anderes WLAN:** Ist das gespeicherte WLAN nicht erreichbar, öffnet das Panel nach
20 Sekunden selbst den Hotspot. Sonst auf der Webseite das neue WLAN eintragen.

## Updates von GitHub

Das Panel prüft etwa eine Minute nach dem Start und danach alle 12 Stunden die
[Releases](https://github.com/flushbug/nspanel-energy/releases) und zeigt eine neuere Version auf der
Webseite unter *Updates* an. **Installiert wird nur auf Wunsch:** *Updates* → *installieren*.
Während des Downloads steht im Modus-Feld „Update“, danach startet das Panel neu; die
Einstellungen bleiben erhalten.

- Wer Updates automatisch will: Webseite → *Anzeige* → „Neue Firmware von GitHub automatisch
  installieren“ (Standard: aus; bis 0.4.0 war es an, ab 0.4.1 ist es nach dem Update aus).
- Sofort prüfen: Webseite → *Updates* → *Jetzt prüfen*.
- **Display-TFT:** Die Webseite zeigt unter *Updates*, ob das TFT im neuesten Release vom TFT auf
  dem Display abweicht (Vergleich der SHA-256-Prüfsumme, die das Panel bei jedem TFT-Upload mitrechnet).
  Installiert wird es nur auf Knopfdruck mit *TFT von GitHub installieren* – das Display ist dabei
  bis zu 15 Minuten dunkel. Bei einem vorher eingespielten TFT steht dort einmalig „Stand unbekannt“.
- Die Verbindung zu GitHub wird per TLS gegen eingebettete Root-Zertifikate geprüft
  (`standalone/src/github_ca.h`, erzeugt von `tools/gen_github_ca.py`).

## Aufbau

Das Nextion-TFT enthält **nur** Hintergrundbilder (Grundbild und Szenen des Spezial-Designs) und die Schriften – keine Komponenten.
Die Firmware zeichnet alle Werte zur Laufzeit: `xstr` für Texte, `fill` für Balken und Akkus,
`picq` für Wallbox-Symbol und Phasen-Blitze (Ausschnitt aus Bild 0 = aus oder Bild 1 = an).
Positionen und Farben kommen aus einer Quelle:

```
tools/render.py ──► out/bg.png, out/bg_active.png   → ins TFT (Nextion Editor)
                ├─► out/preview*.png                 → Vorschau mit Beispielwerten
                ├─► standalone/src/layout.h          → Koordinaten und Farben für die Firmware
                └─► HMI-SETUP.md                     → Anleitung Nextion Editor
tools/scenes.py ──► out/tft/*.png                    → alle Bilder fürs TFT, mit den Szenen
                └─► standalone/src/scenes.h          → Bildnummern für die Firmware
```

`render.py` bricht ab, wenn sich Felder überlappen, ein Font höher als sein Feld ist oder ein
Beispielwert nicht hineinpasst. `render_preview()` entspricht der Zeichenlogik in
`standalone/src/nextion.cpp` – bei Änderungen beide anpassen.

| Änderung | Nötig |
|---|---|
| Position, Farbe, Text, Logik | `render.py` / Firmware ändern, `python tools/render.py`, Firmware bauen |
| Szene des Spezial-Designs | `python tools/scenes.py`, Bilder im Nextion Editor ersetzen, TFT neu erzeugen und hochladen |
| Hintergrundbild oder Schrift | zusätzlich im Nextion Editor ersetzen, TFT neu erzeugen und hochladen |

## Bauen

```powershell
cd standalone
pio run -e nspanel
```

Nach jedem Build liegen in `standalone/bin/` das komplette Image (`-full.bin`, Adresse 0x0) und
das Update-Image (`-ota.bin`). Update aus der Entwicklung: Webseite oder `pio run -e nspanel-ota -t upload`.

`tools/render.py` braucht Python 3 mit Pillow, `tools/scenes.py` zusätzlich NumPy (`pip install pillow numpy`); die Schriften liegen in `fonts/`.

`python tools/sim/run.py` lässt den Zeichencode der Firmware am PC gegen ein simuliertes Display laufen
(braucht g++ oder die MSVC Build Tools), Bilder in `out/sim/`.

**Release veröffentlichen:** `FW_VERSION` in `standalone/platformio.ini` erhöhen, committen, Tag
setzen (`git tag v0.2.1 && git push --tags`). Die GitHub Action baut die Firmware und hängt
`-full.bin`, `-ota.bin` und `tft/nspanel-garage.tft` an das Release.

## Anwendertest

Jedes Release wird im echten Betrieb getestet: [tests/TESTKONZEPT.md](tests/TESTKONZEPT.md)
(Regressions-Suite, Release-Tests, Ablauf über die Issue-Vorlagen *Testlauf* und *Testfehler*).

## Lizenz

Firmware und Werkzeuge: GPL-3.0, siehe [LICENSE](LICENSE).

Schrift: [Montserrat](https://github.com/JulietaUla/Montserrat), dieselbe wie in der evcc-Oberfläche
(in `fonts/` und als daraus erzeugte Nextion-Schriften im TFT), SIL Open Font License 1.1, siehe
[fonts/OFL.txt](fonts/OFL.txt).
