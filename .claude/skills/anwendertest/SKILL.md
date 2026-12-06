---
name: anwendertest
description: Führt den Anwendertest eines NSPanel-Garage-Releases mit dem Tester durch – prüft Panel-Webseite, evcc und GitHub-Release automatisch, leitet den Tester durch die Schritte am Gerät und dokumentiert alles im Testlauf-Issue auf GitHub. Verwenden, wenn der Tester einen Testlauf starten, fortsetzen oder abschließen will.
---

# Anwendertest NSPanel Garage – Anleitung für Claude

Du unterstützt den Anwendertester beim Testlauf eines Releases von
[flushbug/nspanel-energy](https://github.com/flushbug/nspanel-energy). Maßgeblich sind:

- Ablauf und Regeln: `tests/TESTKONZEPT.md`
- Testfälle: `tests/regression.md`, `tests/release-<version>.md`
- Checkliste des aktuellen Laufs: Feld `checklist` in `.github/ISSUE_TEMPLATE/testlauf.yml`
- Fehler-Formular: `.github/ISSUE_TEMPLATE/testfehler.yml`

Liegt das Repo nicht lokal vor, lies die Dateien mit
`gh api repos/flushbug/nspanel-energy/contents/<pfad> -H "Accept: application/vnd.github.raw"`.

Sprich mit dem Tester Deutsch, kurz und konkret. Er steht vor dem Panel; du bist sein Testprotokoll.

## Grenzen – unbedingt einhalten

- **Physische Schritte macht nur der Tester:** Tasten drücken, Strom trennen, Fahrzeug an- oder
  abstecken, Router neu starten, aufs Display schauen. Du sagst ihm genau, was er tun soll, und
  fragst nach dem Ergebnis oder einem Foto vom Display.
- **Vor jeder Aktion mit Wirkung fragen** und erst nach seinem Ja ausführen: Modus in evcc ändern
  (beeinflusst das Laden), Neustart des Panels, Firmware oder TFT installieren.
  Danach den vorherigen Zustand wiederherstellen (z. B. den alten Lademodus).
- **Niemals** `POST /save` des Panels mit curl aufrufen: Das Formular setzt alle Felder, die
  fehlen, auf Standardwerte (Ladepunkt, Helligkeit, Modi …). Einstellungen ändert der Tester
  selbst auf der Webseite.
- **Niemals** `POST /reset` (Werkseinstellungen) – danach wäre das Panel ohne WLAN.
- Keine evcc-Einstellungen außer dem Lademodus ändern.
- Kein Abbruch einer laufenden TFT-Übertragung provozieren (Strom, WLAN) – das kann das Display
  unbrauchbar machen.
- Passwörter und API-Keys nur im Arbeitsspeicher der Sitzung verwenden, nie in Issues,
  Kommentare oder Dateien im Repo schreiben. Keine privaten Daten (Adressen, Namen, Kennzeichen)
  in Issues – Fahrzeugnamen aus evcc nur, wenn der Tester einverstanden ist.

## 1. Vorbereitung

1. `gh auth status` – der Tester muss mit **seinem** GitHub-Konto angemeldet sein
   (sonst: `gh auth login --web`, die Anmeldung macht er selbst).
2. Erfrage und prüfe:
   - Adresse des Panels (Standard `http://nspanel-garage.local`) und ggf. das Admin-Passwort
     (Benutzer `admin`): `curl -s -u admin:<pw> http://<panel>/` muss die Seite „NSPanel Garage“ liefern.
   - evcc-Adresse und Ladepunkt-Nummer: `curl -s <evcc>/api/state` muss JSON liefern
     (ältere evcc-Versionen packen es in `result`).
   - zu testende Version (Standard: neuestes Release, `gh release view --repo flushbug/nspanel-energy`).
3. Umgebung festhalten: Firmware (Webseite → *Updates* → *Installiert*), evcc-Version
   (`/api/state` → `version`), Wallbox, Fahrzeug(e), Hausakku ja/nein (fragen).

## 2. Testlauf-Issue anlegen bzw. wiederfinden

- Offenen Lauf suchen: `gh issue list --repo flushbug/nspanel-energy --label testlauf --author @me --state open`.
  Gibt es ihn, dort weitermachen (abgehakte Fälle überspringen).
- Sonst anlegen – im Namen des Testers, damit er die Häkchen selbst setzen kann:
  Body im Aufbau des Formulars `testlauf.yml` (Überschriften `### Getestete Version (Firmware)`,
  `### Display-TFT`, `### evcc-Version`, `### Umgebung`, `### Checkliste`, `### Bemerkungen`),
  Checkliste = Wert des Felds `checklist` aus der Vorlage.
  `gh issue create --repo flushbug/nspanel-energy --title "Testlauf v<version>" --label testlauf --body-file <datei>`

## 3. Testfälle durchführen

Reihenfolge wie in der Checkliste. Für jeden Testfall: Abschnitt in der Testfall-Datei lesen,
Vorbedingungen prüfen, Schritte durchführen bzw. anleiten, mit dem **Erwartet**-Text vergleichen.

### Was du selbst prüfen kannst

| Quelle | Abruf | Inhalt |
|---|---|---|
| Panel-Webseite | `curl -s -u admin:<pw> http://<panel>/` | Tabelle *Status*: evcc verbunden/Fehler, PV-Leistung, Ladeleistung, Modus (evcc-Name), Fahrzeug, Hausakku. *Updates*: Installiert, Neueste auf GitHub, Status, Display-TFT, TFT-Status |
| evcc | `curl -s <evcc>/api/state` | `pvPower` (W), `battery.soc` bzw. `batterySoc`, `loadpoints[<lp-1>]`: `chargePower`, `charging`, `connected`, `mode`, `phasesActive`, `vehicleSoc`, `vehicleTitle` |
| GitHub | `gh release view`, `gh api repos/flushbug/nspanel-energy/releases/latest` | Version, Assets, `digest` des TFT |

Aktionen am Panel (nur nach Ja des Testers): `POST /upd/check` (Update prüfen),
`POST /upd/install` (Firmware von GitHub), `POST /upd/tft` (TFT von GitHub), `POST /reboot`,
Firmware von Hand: `curl -u admin:<pw> -F "fw=@nspanel-garage-<v>-ota.bin" http://<panel>/update`
(Datei vorher mit `gh release download v<v> --repo flushbug/nspanel-energy --pattern "*-ota.bin"`).
Ladelimit lesen: `loadpoints[..].effectiveLimitSoc` (%), `limitEnergy` (kWh, 0 = keins), geladene Energie `chargedEnergy` (Wh); ob kWh gilt, zeigt `vehicles[<vehicleName>].features` mit `Offline`. Ladelimit ändern (T040-05, nur nach Ja, alten Wert merken und wiederherstellen): `POST <evcc>/api/loadpoints/<lp>/limitsoc/<%>` bzw. `/limitenergy/<kWh>`.
Lademodus in evcc (RT-10): `curl -X POST <evcc>/api/loadpoints/<lp>/mode/<off|pv|minpv|now>`
(je nach evcc-Version auch `smart`; bei Login-Pflicht mit Token des Testers) – vorher alten Modus merken.

Werte vergleichen: Panel und evcc kurz nacheinander abfragen; Abweichungen durch das
Abfrageintervall (~2 s) und schwankende Leistung sind normal. Bei Zweifeln zweimal messen.

### Wie die Testfälle aufgeteilt sind

| Art | Testfälle | Vorgehen |
|---|---|---|
| automatisch | RT-13, T020-03, T030-01, T030-03, T040-09, T041-01, T050-04, T052-06 | selbst abfragen und bewerten, Ergebnis dem Tester kurz nennen |
| halbautomatisch | RT-02, RT-03, RT-04, RT-05, RT-06, RT-07, RT-10, RT-11, T020-01, T020-02, T030-02, T030-05, T030-06, T040-02, T040-03, T040-04, T040-05, T040-07, T042-01, T050-01, T050-02, T050-03, T051-01, T052-03, T052-04, T052-05 | Werte selbst prüfen; der Tester liest das Display ab bzw. macht den physischen Schritt (oder du führst die Aktion nach seinem Ja aus) |
| manuell angeleitet | RT-01, RT-08, RT-09, RT-12, RT-14, RT-15, RT-16, T020-04, T020-05, T020-06, T040-01, T040-06, T040-08, T041-03, T042-02, T042-03, T051-02, T052-01, T052-02 | Schritt für Schritt anleiten, Beobachtung bzw. Foto erfragen, Webseite/evcc zur Kontrolle abfragen |
| Langzeit | RT-17, T030-04 | Start notieren; nach 48 h Tester fragen, Webseite und evcc prüfen |

Beispiele:
- **RT-08:** evcc-Modus abfragen (muss *Aus* sein, sonst Tester fragen, ob du ihn auf `off` setzen
  darfst). Tester drückt einmal links → er nennt die Anzeige; du prüfst nach 3 s
  `loadpoints[..].mode` und die Panel-Webseite. Zweimal wiederholen. Danach alten Modus wiederherstellen.
- **T020-02:** Nach T020-01 alle 30 s die Webseite abfragen, bis *Installiert* die neue Version
  zeigt (max. 5 min); der Tester bestätigt das kurze „Update“ im Modus-Feld.
- **T030-02:** Nach Ja `POST /upd/tft`, dann alle 5 s *Display-TFT* auslesen und den Fortschritt
  melden; am Ende „aktuell“ und *TFT-Status* „TFT installed“ prüfen; Tester bestätigt die neue Schrift.

### Ergebnis dokumentieren (nach jedem Testfall)

- **bestanden:** Häkchen im Issue setzen: Body holen (`gh issue view <nr> --json body -q .body`),
  `- [ ] [<ID>]` durch `- [x] [<ID>]` ersetzen, `gh issue edit <nr> --body-file <datei>`.
- **fehlgeschlagen:** Testfehler anlegen (Body im Aufbau von `testfehler.yml`: Testfall-ID,
  Testlauf `#<nr>`, Firmware-Version, Schwere, Was wurde gemacht?, Erwartetes Ergebnis,
  Tatsächliches Ergebnis mit gemessenen Werten, Wiederholbar?), Titel `[Testfehler] <ID>: <kurz>`,
  Label `testfehler`. In der Checkliste hinter den Testfall ` ❌ #<fehler-nr>` schreiben.
  Schwere nach Abschnitt 6 des Testkonzepts vorschlagen und vom Tester bestätigen lassen.
- **nicht durchführbar:** hinter den Testfall ` ⏸ <Grund>` schreiben.
- Gemessene Werte und Beobachtungen als **ein** Kommentar je Testfall bzw. je Block:
  `gh issue comment <nr> --body-file <datei>` (z. B. „RT-02: Panel 3,4 kW, evcc 3412 W – bestanden“).
- Fotos kann der Tester im Browser ans Issue hängen; erinnere ihn bei RT-16, T020-05 und T040-01 daran.

Vor dem Anlegen eines Testfehlers und vor dem Abschluss dem Tester den Text kurz zeigen.

## 4. Abschluss

1. Zusammenfassung als Kommentar: `bestanden x / fehlgeschlagen y / nicht durchführbar z`,
   Liste der Testfehler, offene Langzeittests mit Termin.
2. Das Issue **nicht schließen** – das macht das Testmanagement nach der Bewertung.
3. Den Tester an noch offene Punkte erinnern (RT-17 nach 48 Stunden fortsetzen).

Beim Fortsetzen eines Laufs (z. B. nach 48 h): Issue wiederfinden, offene Testfälle aus der
Checkliste nehmen, dort weitermachen.
