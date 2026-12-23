# Testkonzept – Anwendertest NSPanel Garage

Ziel: Jede veröffentlichte Version wird vor dem Einsatz bei allen Anwendern im echten Betrieb
geprüft – nachvollziehbar, wiederholbar und vollständig auf GitHub dokumentiert.

## 1. Rollen

| Rolle | Aufgabe |
|---|---|
| **Entwicklung / Testmanagement** (Maintainer des Repos) | Release bauen, Testfälle pflegen, Testlauf freigeben, Fehler analysieren und beheben, Testlauf abschließen |
| **Anwendertester** | Testfälle an der eigenen Installation durchführen, Ergebnisse und Fehler über GitHub melden |

Voraussetzung für Tester: ein (kostenloses) GitHub-Konto, um Issues anzulegen und zu kommentieren.

## 2. Testgegenstand und Umfang

- Firmware (`nspanel-garage-<version>-ota.bin` / `-full.bin`) und Display-TFT (`nspanel-garage.tft`)
  eines Releases aus [Releases](https://github.com/flushbug/nspanel-energy/releases)
- Getestet wird **im echten Betrieb**: Sonoff NSPanel EU, eigenes WLAN, eigene evcc-Instanz, eigene Wallbox
  und Fahrzeuge. Testdaten sind die realen Werte aus evcc.
- Nicht Teil des Anwendertests: Bauen der Firmware, Nextion-Editor, Erstinstallation über USB.

## 3. Teststufen und Testfälle

| Suite | Datei | Wann |
|---|---|---|
| **Regression** – Grundfunktionen, die in jeder Version funktionieren müssen | [regression.md](regression.md) | bei **jedem** Release |
| **Release-Tests** – neue oder geänderte Funktionen einer Version | [release-0.2.0.md](release-0.2.0.md), [release-0.3.0.md](release-0.3.0.md), [release-0.4.0.md](release-0.4.0.md), [release-0.4.1.md](release-0.4.1.md), [release-0.4.2.md](release-0.4.2.md), [release-0.5.0.md](release-0.5.0.md), [release-0.5.1.md](release-0.5.1.md), [release-0.5.2.md](release-0.5.2.md), [release-0.5.3.md](release-0.5.3.md), [release-0.6.0.md](release-0.6.0.md), [release-0.6.1.md](release-0.6.1.md), [release-0.7.0.md](release-0.7.0.md), [release-0.7.1.md](release-0.7.1.md), [release-0.7.2.md](release-0.7.2.md), … | einmal für die jeweilige Version |

Jeder Testfall hat eine feste ID (`RT-xx` für Regression, `T<version>-xx` für Release-Tests), eine
Priorität, Vorbedingungen, Schritte und ein erwartetes Ergebnis.

| Priorität | Bedeutung |
|---|---|
| **P1** | Kernfunktion – muss bestanden sein, sonst keine Freigabe |
| **P2** | wichtig – Fehler wird vor dem nächsten Release behoben |
| **P3** | optional / aufwendig – durchführen, wenn möglich |

## 4. Ablauf eines Testlaufs (über GitHub)

```
Release veröffentlicht ──► Testlauf-Issue anlegen ──► Testfälle durchführen ──► Ergebnisse im Issue
                                                            │
                                                     Fehler gefunden? ──► Testfehler-Issue ──► Fix ──► Nachtest
                                                            │
                                           alle P1 bestanden, keine offenen kritischen Fehler ──► Testlauf geschlossen
```

1. **Freigabe zum Test:** Das Testmanagement veröffentlicht das Release und die Testfälle und
   informiert den Tester.
2. **Testlauf anlegen:** Der Tester legt unter *Issues → New issue →* **„Testlauf“** ein Issue an
   (Titel z. B. `Testlauf v0.3.0`) und trägt seine Umgebung ein (Firmware, TFT, evcc-Version, Wallbox).
   Das Issue enthält die Checkliste aller Testfälle des Laufs.
3. **Durchführen:** Testfälle in der Reihenfolge der Checkliste durchführen. Nach jedem Testfall:
   - **bestanden:** Häkchen in der Checkliste setzen,
   - **fehlgeschlagen:** Häkchen nicht setzen, hinter dem Testfall `❌ #<Issue-Nr.>` notieren und
     einen **„Testfehler“** anlegen (Schritt 4),
   - **blockiert / nicht durchführbar:** hinter dem Testfall `⏸ Grund` notieren
     (z. B. „kein Hausakku vorhanden“).
   Auffälligkeiten ohne klaren Fehler als Kommentar im Testlauf festhalten.
4. **Fehler melden:** *New issue →* **„Testfehler“**: Testfall-ID, Version, was gemacht wurde, was
   erwartet und was tatsächlich passiert ist, Schwere, möglichst mit Foto vom Display oder Screenshot
   der Webseite. Im Testlauf auf das Fehler-Issue verweisen.
5. **Abschluss durch den Tester:** Zusammenfassung als Kommentar im Testlauf
   (`bestanden x / fehlgeschlagen y / blockiert z`) – damit ist die Rückmeldung abgegeben.
6. **Bewertung durch das Testmanagement:** Fehler werden analysiert und behoben; Fehlerbehebungen
   kommen als neue Version (z. B. 0.3.1). Der Tester testet den Fehler nach (Kommentar im
   Fehler-Issue) und das Testmanagement schließt es.
7. **Freigabe:** Der Testlauf wird geschlossen, wenn das Abnahmekriterium erfüllt ist.

### Testlauf mit Claude (optional)

Der Tester kann den Lauf von Claude Code begleiten lassen. Claude fragt Panel-Webseite, evcc und
GitHub selbst ab, leitet die Schritte am Gerät an (Tasten, Strom, Fahrzeug macht weiter der
Tester) und pflegt Checkliste, Kommentare und Testfehler im Testlauf-Issue.

1. Einmalig: [Claude Code](https://claude.com/claude-code) und die
   [GitHub CLI](https://cli.github.com/) installieren, `gh auth login --web` mit dem eigenen
   GitHub-Konto; der Rechner muss im selben Netz wie Panel und evcc sein.
2. `gh repo clone flushbug/nspanel-energy`, im Ordner `claude` starten.
3. `/anwendertest` eingeben (Anleitung: [.claude/skills/anwendertest/SKILL.md](../.claude/skills/anwendertest/SKILL.md)).

Claude fragt vor jeder Aktion mit Wirkung (Lademodus ändern, Neustart, Update) nach und ändert
keine Einstellungen des Panels.

## 5. Abnahmekriterium

- alle **P1**-Testfälle bestanden,
- kein offener Testfehler mit Schwere **kritisch** oder **hoch**,
- jeder nicht bestandene P2/P3-Testfall hat ein Fehler-Issue oder einen begründeten Vermerk.

## 6. Schwere von Fehlern

| Schwere | Beispiel |
|---|---|
| **kritisch** | Panel startet nicht, Display bleibt dunkel, Update macht das Gerät unbrauchbar |
| **hoch** | falsche Werte, Modus wird falsch an evcc übergeben, Tasten ohne Funktion |
| **mittel** | Funktion eingeschränkt, es gibt einen Umweg |
| **niedrig** | Optik, Texte, Kleinigkeiten |

## 7. Labels auf GitHub

| Label | Verwendung |
|---|---|
| `testlauf` | Testlauf-Issues (wird von der Vorlage gesetzt) |
| `testfehler` | im Test gefundene Fehler (wird von der Vorlage gesetzt) |
| `bug` | bestätigter Fehler in der Software |
| `bestanden` / `nicht bestanden` | Ergebnis beim Schließen eines Testlaufs |

## 8. Pflege

- Jede neue Funktion bekommt im Release eine Datei `release-<version>.md` mit Testfällen.
- Funktionen, die dauerhaft wichtig sind, werden danach in die Regressions-Suite übernommen.
- Die Checkliste in `.github/ISSUE_TEMPLATE/testlauf.yml` wird bei jedem Release aktualisiert.
