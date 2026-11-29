# Release-Tests v0.2.0

Neu in 0.2.0: erstes GitHub-Release mit **automatischen Firmware-Updates** von GitHub,
Update-Bereich auf der Webseite, Display-TFT mit der Schrift **Montserrat** (wie die evcc-Oberfläche),
Fahrzeugname in Fettschrift.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

> **Hinweis zur Reihenfolge:** Da 0.3.0 bereits veröffentlicht ist, aktualisiert sich ein Panel mit
> 0.2.0 etwa eine Minute nach dem Start selbst auf 0.3.0. Genau das ist der wichtigste Test dieses
> Releases (T020-02). Die Tests T020-05 und T020-06 werden deshalb mit dem neuen TFT durchgeführt,
> das in [release-0.3.0.md](release-0.3.0.md) (T030-02) installiert wird.

| ID | Titel | Prio |
|---|---|---|
| [T020-01](#t020-01) | Firmware 0.2.0 von Hand einspielen | P1 |
| [T020-02](#t020-02) | Automatisches Update auf die neueste Version | P1 |
| [T020-03](#t020-03) | Update-Bereich auf der Webseite | P2 |
| [T020-04](#t020-04) | Automatische Updates abschalten | P2 |
| [T020-05](#t020-05) | Darstellung mit Montserrat | P2 |
| [T020-06](#t020-06) | Fahrzeugname | P2 |

---

### T020-01
**Firmware 0.2.0 von Hand einspielen** · P1

Vorbedingung: Panel mit älterer Firmware (0.1.x). Datei `nspanel-garage-0.2.0-ota.bin` aus dem
[Release v0.2.0](https://github.com/flushbug/nspanel-energy/releases/tag/v0.2.0) heruntergeladen.
1. Webseite des Panels öffnen, im Bereich *Firmware-Update* die Datei wählen,
   *Hochladen und installieren*.
2. Warten, bis das Panel neu gestartet ist (etwa 30 s).

**Erwartet:** Meldung „Update installiert“, Panel startet neu und zeigt wieder Werte an.
WLAN, evcc-Adresse und alle anderen Einstellungen sind erhalten. Auf der Webseite gibt es den
neuen Bereich *Updates*.

### T020-02
**Automatisches Update auf die neueste Version** · P1

Vorbedingung: T020-01 durchgeführt, *Neue Firmware von GitHub automatisch installieren* ist an (Standard).
1. Nach dem Start von 0.2.0 nichts tun und das Display beobachten (etwa 1–3 Minuten).
2. Danach die Webseite öffnen.

**Erwartet:** Etwa eine Minute nach dem Start steht im Modus-Feld kurz „Update“, danach startet das
Panel neu. Auf der Webseite unter *Updates*: *Installiert* = **0.3.0**, Status „up to date (v0.3.0)“.
Einstellungen sind erhalten, die Anzeige funktioniert wie vorher.

### T020-03
**Update-Bereich auf der Webseite** · P2

1. Auf der Webseite unter *Updates* auf *Jetzt prüfen* klicken, nach ein paar Sekunden die Startseite neu laden.

**Erwartet:** *Neueste auf GitHub* zeigt die neueste Version (derzeit v0.3.0), der Status lautet
„up to date (v0.3.0)“. Kein Knopf zum Installieren, da bereits aktuell.

### T020-04
**Automatische Updates abschalten** · P2

1. Unter *Anzeige* den Haken *Neue Firmware von GitHub automatisch installieren* entfernen, speichern.
2. Panel neu starten (*Gerät → Neustart*), Webseite erneut öffnen.
3. Haken wieder setzen und speichern (Auslieferungszustand für die weiteren Tests).

**Erwartet:** Nach dem Neustart ist der Haken weiterhin entfernt, der Status unter *Updates* lautet
„automatic updates off“. Nach Schritt 3 ist der Haken wieder gesetzt.

### T020-05
**Darstellung mit Montserrat** · P2

Vorbedingung: neues TFT installiert (T030-02).
1. Display bei Laden und ohne Laden ansehen, Foto im Testlauf anhängen.

**Erwartet:** Alle Texte in der neuen, runderen Schrift (wie die evcc-Oberfläche). Große Werte
bis „24,4 kW“ passen vollständig ins Feld, nichts überlappt mit den Symbolen links,
nichts ist am rechten Rand abgeschnitten.

### T020-06
**Fahrzeugname** · P2

Vorbedingung: Fahrzeug angesteckt, in evcc ist ein Fahrzeug zugeordnet.
1. Namen unter den Phasen-Blitzen ansehen. 2. Falls möglich: anderes Fahrzeug zuordnen bzw. anstecken.

**Erwartet:** Der Name aus evcc steht grau und fett, mittig unter den Blitzen und ist vollständig
lesbar. Bei einem Fahrzeugwechsel wechselt der Name, ohne dass Reste des alten Namens stehen bleiben.
Ohne Fahrzeug ist kein Name zu sehen.
