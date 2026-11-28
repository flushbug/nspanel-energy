# HMI-Einrichtung im Nextion Editor (einmalig)

Automatisch erzeugt von `tools/render.py` - nicht von Hand bearbeiten.

Die HMI-Datei enthält **keine Komponenten**. Die Firmware zeichnet alle Werte zur Laufzeit
mit `xstr`, `fill` und `picq` an die Positionen aus `tools/render.py`.

## 1. Neues Projekt

- Device: **NX4832F035_011** (Discovery, 3.5", 480 x 320)
- Display Direction: **270 (Horizontal)** – beim NSPanel EU steht das Bild mit 90 auf dem Kopf
- Character encoding: **iso-8859-1**

## 2. Bilder (Picture-Liste, Reihenfolge = ID)

| ID | Datei | Zweck |
|---|---|---|
| 0 | `out/bg.png` | Seitenhintergrund (Wallbox-Symbol grau, Phasen-Blitze leer) |
| 1 | `out/bg_active.png` | Quelle für Wallbox-Symbol grün und gefüllte Blitze |

## 3. Fonts (Tools > Font Generator, Code page **ISO-8859-1**, Reihenfolge = ID)

| ID | Font | Height |
|---|---|---|
| 0 | Arial | 24 |
| 1 | Arial Bold | 40 |
| 2 | Arial Bold | 64 |

"Arial Bold" = Arial mit Häkchen bei *Bold*.

## 4. Program.s

Die Zeile `baud=9600` in **`baud=115200`** ändern. Die Firmware spricht das Display mit 115200 Baud an;
passt die Zeile nicht, bleibt es beim Hintergrundbild ohne Werte
und das Display zeigt nur den Hintergrund.

## 5. Seite

- Seite `page0` in **`main`** umbenennen
- `sta` = **image**, `pic` = **0**
- Event *Postinitialize*: `sendme`
  (meldet der Firmware jedes Neuladen der Seite, danach wird alles neu gezeichnet)

## 6. Kompilieren

*File > TFT file output* → `nspanel-garage.tft`, danach nach
auf der Webseite des Panels unter *Display-TFT hochladen* einspielen.

Ein neues TFT ist nur nötig, wenn sich Bilder oder Fonts ändern.
