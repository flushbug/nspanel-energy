# Release-Tests v0.6.0

**Spezial-Design fürs ganze Jahr.** Die Weihnachtsdeko aus 0.5.3 wird zu einer saisonalen Deko für
alle Jahreszeiten und Feste:

| Motiv | Zeitraum |
|---|---|
| Winter | 7. Januar bis Ende Februar |
| Valentinstag | 14. Februar |
| Fasching | Weiberfastnacht bis Faschingsdienstag (nach Ostern berechnet) |
| Frühling | März bis Mai |
| Ostern | Palmsonntag bis Ostermontag |
| Sommer | Juni bis August |
| Erntedank | 1. Sonntag im Oktober und die Woche danach |
| Herbst | September bis November |
| Halloween | 24. bis 31. Oktober |
| St. Martin | 4. bis 11. November |
| Advent | 1. Advent bis 23. Dezember, eine Kerze mehr nach jedem Adventssonntag |
| Weihnachten | 24. Dezember bis 6. Januar |
| Silvester | 31. Dezember und 1. Januar |

Feste gehen vor der Jahreszeit. Die Deko liegt nur auf freien schwarzen Flächen und wird nur mit
Display-Grundbefehlen gezeichnet: das **TFT bleibt unverändert**. Nach jedem vollständigen Neuaufbau
des Displays wird sie in kleinen Portionen nachgezeichnet (etwa 1–3 Sekunden, ab 0.6.1 bis etwa 6 Sekunden), danach wechselt pro
Sekunde ein kleiner Teil (Lichter, Flammen, Sterne).

Webseite → *Anzeige* → „Spezial-Design“: **Jahreszeiten und Feste** (Standard), **nur Feste** oder
**aus**. Die frühere Einstellung „immer“ entfällt; wer sie gewählt hatte, bekommt „nur Feste“.
Unter *Status* steht das aktuelle Motiv.

Zum Testen lässt sich jedes Motiv unabhängig vom Datum anzeigen:
`http://<Panel>/saison?motiv=herbst` (Namen: winter, valentin, fasching, fruehling, ostern, sommer,
erntedank, herbst, halloween, martin, advent1 … advent4, weihnachten, silvester).
Zurück zum Kalender mit `http://<Panel>/saison?motiv=` oder einem Neustart.

Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T060-01](#t060-01) | Advent nach Kalender | P1 |
| [T060-02](#t060-02) | Bedienung bleibt flüssig | P1 |
| [T060-03](#t060-03) | Alle Motive ansehen | P2 |
| [T060-04](#t060-04) | Einstellung „nur Feste“ und „aus“ | P2 |
| [T060-05](#t060-05) | Kerzenwechsel am Adventssonntag | P3 |

---

### T060-01
**Advent nach Kalender** · P1

Vorbedingung: Zeitraum 7. bis 23. Dezember, „Spezial-Design“ = Jahreszeiten und Feste.
1. Update einspielen, warten bis die Uhrzeit synchronisiert ist (Webseite → *Status* → Uhrzeit).
2. Display ansehen, Webseite → *Status* → „Spezial-Design“.

**Erwartet:** Tannengirlande oben, Adventskranz zwischen den Tasten mit so vielen brennenden Kerzen
wie Adventssonntage vergangen sind (ab 6.12. zwei, ab 13.12. drei, ab 20.12. vier), Päckchen links
und Strohsterne rechts. Die Flammen flackern, die Sterne blinken. Alle Werte bleiben vollständig
lesbar, nichts wird überdeckt. *Status* zeigt `advent2` (bzw. 3 oder 4).

### T060-02
**Bedienung bleibt flüssig** · P1

1. Mehrmals schnell hintereinander Modus und Ladelimit wechseln.
2. Panel neu starten und gleich nach dem Erscheinen der Werte die Tasten drücken.
3. Einstellungen auf der Webseite speichern (löst einen Neuaufbau aus).

**Erwartet:** Die Tasten reagieren wie bisher ohne Verzögerung, Werte aktualisieren sich weiter. Die
Deko baut sich nach einem Neuaufbau in ein bis drei Sekunden wieder auf, ohne dass Werte fehlen
oder flackern.

### T060-03
**Alle Motive ansehen** · P2

1. Nacheinander `http://<Panel>/saison?motiv=<Name>` für alle Namen aus der Liste oben aufrufen und
   jeweils ein paar Sekunden aufs Display schauen.
2. Am Ende `http://<Panel>/saison?motiv=` aufrufen.

**Erwartet:** Jedes Motiv erscheint innerhalb weniger Sekunden, das vorige verschwindet vollständig
(keine Reste). Keine Werte, Beschriftungen oder Symbole werden überdeckt, auch nicht der
Fahrzeugname. Nach Schritt 2 ist wieder das Motiv nach Kalender zu sehen. Fotos von Motiven, die
schlecht aussehen oder schwer erkennbar sind, gern als Kommentar.

### T060-04
**Einstellung „nur Feste“ und „aus“** · P2

1. Webseite → *Anzeige* → „Spezial-Design“ = **aus**, speichern.
2. „nur Feste“, speichern. Im Advent bleibt der Kranz; mit `…/saison?motiv=` ist das sichtbar.
3. Wieder „Jahreszeiten und Feste“, speichern, Panel neu starten.

**Erwartet:** Bei „aus“ verschwindet die Deko innerhalb weniger Sekunden vollständig. Bei „nur
Feste“ erscheint sie an Festtagen (jetzt: Advent), an normalen Tagen nicht. Die Einstellung bleibt
nach dem Neustart erhalten.

### T060-05
**Kerzenwechsel am Adventssonntag** · P3

Vorbedingung: Panel läuft über Mitternacht in einen Adventssonntag (13.12. oder 20.12.).

**Erwartet:** Am Sonntagmorgen brennt eine Kerze mehr, ohne Neustart. Am 24.12. erscheint der
Weihnachtsbaum, am 31.12. das Silvester-Motiv.
