# HMI-Einrichtung im Nextion Editor (einmalig)

Automatisch erzeugt von `tools/render.py` - nicht von Hand bearbeiten.

Die HMI-Datei enthält **keine Komponenten**. Die Firmware zeichnet alle Werte zur Laufzeit
mit `xstr`, `fill` und `picq` an die Positionen aus `tools/render.py`.

## 1. Neues Projekt

- Device: **NX4832F035_011** (Discovery, 3.5", 480 x 320)
- Display Direction: **270 (Horizontal)** – beim NSPanel EU steht das Bild mit 90 auf dem Kopf
- Character encoding: **iso-8859-1**

## 2. Bilder (Picture-Liste, Reihenfolge = ID)

Alle Dateien aus `out/tft/` in der Reihenfolge ihrer Nummer hinzufügen. Die Nummer im Dateinamen
muss mit der ID in der Picture-Liste übereinstimmen. Erzeugt werden sie mit `python tools/scenes.py`.

| ID | Datei | Zweck |
|---|---|---|
| 0 | `00-grund.png` (= `out/bg.png`) | Seitenhintergrund (Wallbox-Symbol grau, Phasen-Blitze leer) |
| 1 | `01-grund-aktiv.png` (= `out/bg_active.png`) | Quelle für Wallbox-Symbol grün und gefüllte Blitze |
| 2–17 | `02-winter.png` … `17-silvester.png` | Szenen des Spezial-Designs |
| 18–30 | `18-winter-aktiv.png` … `30-silvester-aktiv.png` | dazu je Szene: aktive Symbole, leere Seitenspalten |

Szenenbilder erneuern: Bilder 2 bis 30 aus der Liste löschen und die neuen Dateien 02 bis 30 in der
Reihenfolge ihrer Nummer wieder hinzufügen. Die Bilder 0 und 1 bleiben stehen.

## 3. Fonts (Tools > Font Generator, Code page **ISO-8859-1**, Reihenfolge = ID)

| ID | Font | Height | Font name |
|---|---|---|---|
| 0 | Montserrat Medium | 24 | `montserrat24` |
| 1 | Montserrat + Bold | 40 | `montserrat40b` |
| 2 | Montserrat + Bold | 64 | `montserrat64b` |

Vorher die beiden Dateien aus `fonts/` in Windows installieren (Rechtsklick → *Installieren*):
der Font Generator bietet nur installierte Schriften an. Windows zeigt sie als
*Montserrat Medium* (Häkchen bei *Bold* aus) und *Montserrat* (das ist die Bold-Datei,
Häkchen bei *Bold* an – es werden die echten Bold-Glyphen genommen, nichts künstlich verfettet).
Montserrat ist die Schrift der evcc-Oberfläche,
Lizenz SIL Open Font License 1.1 (`fonts/OFL.txt`).

## 4. Program.s

Die Zeile `baud=9600` in **`baud=115200`** ändern. Die Firmware spricht das Display mit 115200 Baud an;
passt die Zeile nicht, bleibt es beim Hintergrundbild ohne Werte
und das Display zeigt nur den Hintergrund.

Ganz oben, direkt unter `int sys0=0,sys1=0,sys2=0`, eine eigene Zeile **`int scenes=116`** ergänzen
(Variablen müssen vor allen Befehlen wie `baud=` stehen, sonst bricht der Compiler ab). Daran erkennt die Firmware ab v0.7.0, dass
die Szenen im TFT sind. Fehlt die Zeile, zeigt sie das einfachere Spezial-Design aus v0.6.

## 5. Seite

- Seite `page0` in **`main`** umbenennen
- `sta` = **image**, `pic` = **0**
- Event *Postinitialize*: `sendme`
  (meldet der Firmware jedes Neuladen der Seite, danach wird alles neu gezeichnet)

## 6. Kompilieren

*File > TFT file output* → `nspanel-garage.tft`, danach auf der Webseite des Panels unter
*Display-TFT hochladen* einspielen. Für eine Veröffentlichung HMI und TFT als
`tft/nspanel-garage.HMI` und `tft/nspanel-garage.tft` ablegen: Die Release-Action hängt das TFT
an jedes Release.

Ein neues TFT ist nur nötig, wenn sich Bilder oder Fonts ändern.
