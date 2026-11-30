# Release-Tests v0.4.1

Neu in 0.4.1: **Firmware-Updates nur noch auf Wunsch.** Das Panel prüft weiter alle 12 Stunden und
zeigt eine neue Version auf der Webseite an, installiert sie aber nur per Knopf *installieren*.
Die automatische Installation ist eine Einstellung (Standard: aus). Panels, die bis 0.4.0 mit der
alten Voreinstellung „an“ liefen, stehen nach dem Update auf 0.4.1 auf „aus“.
Im Bereich *Updates* heißt die Zeile jetzt *Installation* („nur per Knopf“ / „automatisch“).

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T041-01](#t041-01) | Nach dem Update: Installation nur per Knopf | P1 |
| [T041-02](#t041-02) | Neue Version wird angezeigt, nicht installiert | P1 |
| [T041-03](#t041-03) | Automatische Installation einschalten | P2 |

---

### T041-01
**Nach dem Update: Installation nur per Knopf** · P1

1. 0.4.1 über *Updates* → *installieren* einspielen (bei 0.4.0 mit automatischer Installation
   geschieht das ggf. von selbst – das ist das letzte Mal).
2. Webseite → *Updates* und → *Anzeige* ansehen.

**Erwartet:** *Installiert* 0.4.1, Zeile *Installation*: „nur per Knopf“; der Haken
„Neue Firmware von GitHub automatisch installieren“ ist **aus**. Alle anderen Einstellungen sind
unverändert.

### T041-02
**Neue Version wird angezeigt, nicht installiert** · P1

Vorbedingung: Es gibt ein neueres Release als die installierte Version (wird vom Testmanagement
angekündigt), automatische Installation aus.
1. Panel mindestens 15 Minuten nach dem Start laufen lassen bzw. *Jetzt prüfen* klicken.

**Erwartet:** *Updates* zeigt die neue Version und den Knopf *… installieren*; das Panel installiert
**nicht** von selbst (*Installiert* bleibt, kein „Update“ im Modus-Feld, kein Neustart).

### T041-03
**Automatische Installation einschalten** · P2

1. Haken „Neue Firmware von GitHub automatisch installieren“ setzen, speichern, Panel neu starten.
2. Webseite → *Updates* ansehen. 3. Haken wieder entfernen, speichern.

**Erwartet:** 1./2. Zeile *Installation*: „automatisch (Prüfung alle 12 Stunden)“, der Haken bleibt
nach dem Neustart gesetzt. 3. Wieder „nur per Knopf“.
