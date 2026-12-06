# Release-Tests v0.5.3

Kleinere Korrekturen nach einem Code-Review:

- **Ladelimit-Taste robuster:** Wert und Art des Ladelimits (% bzw. kWh) werden zusammen an den
  evcc-Abfrageteil übergeben. Bisher konnte bei schnellen Tastendrücken ein Druck verloren gehen,
  während der vorige gerade an evcc geschickt wurde.
- **Uhrzeit:** Das Panel holt die Uhrzeit per NTP (pool.ntp.org) und zeigt sie auf der Webseite
  unter *Status* („Uhrzeit“).
- Interne Aufräumarbeiten (Zahlenformat im Formular *Vollausschlag*, Display-Befehle gepuffert).
  Das **TFT bleibt unverändert**.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T053-01](#t053-01) | Ladelimit: schnelle Tastendrücke | P1 |
| [T053-02](#t053-02) | Webseite: Uhrzeit | P2 |
| [T053-03](#t053-03) | Display nach dem Update | P2 |

---

### T053-01
**Ladelimit: schnelle Tastendrücke** · P1

Vorbedingung: Fahrzeug angesteckt.
1. Rechte Taste drei- bis viermal schnell hintereinander drücken.
2. Einige Sekunden warten, Display, Webseite (*Letzte Taste*, *Letzter Befehl an evcc*) und evcc vergleichen.

**Erwartet:** Das Display springt bei jedem Druck eine Stufe weiter. Nach ein paar Sekunden zeigen
Display, Webseite und evcc dasselbe Ladelimit, nämlich die zuletzt angezeigte Stufe.

### T053-02
**Webseite: Uhrzeit** · P2

1. Webseite → *Status* ansehen, nach einem Neustart erneut.

**Erwartet:** Zeile „Uhrzeit“ mit aktuellem Datum und Uhrzeit (Ortszeit, z. B. „06.12.2026 14:05“).
Direkt nach dem Start kurz „noch nicht synchronisiert“, nach spätestens etwa einer Minute die Uhrzeit.

### T053-03
**Display nach dem Update** · P2

1. Nach dem Update einige Minuten zusehen, dabei Modus und Ladelimit wechseln.

**Erwartet:** Alle Werte werden wie gewohnt angezeigt, nichts flackert oder bleibt hängen, die
Tasten reagieren wie bisher. Auffälligkeiten bitte mit Foto melden.
