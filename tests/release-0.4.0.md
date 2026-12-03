# Release-Tests v0.4.0

Neu in 0.4.0 ([Feature-Request #2](https://github.com/flushbug/nspanel-energy/issues/2), Variante B):
- **Linke Taste = Modus**, rechte Taste = Ladelimit. Beide schalten reihum weiter
  (Modus: Aus → Smart → Sofort → Aus …).
- Über jeder Taste steht, was sie tut: *Ladelimit* mit dem aktuellen Wert, *Modus* mit dem Modus.
  Die Pfeile sind weg; das TFT bleibt unverändert.
- Fahrzeug mit Ladestand: Limit in **%** (Standard 50, 60, 70, 80, 90, 100). Fahrzeug ohne
  Ladestand (evcc „Offline“ oder Gastfahrzeug): Limit in **kWh** (Standard 5, 10, 20, 30, 40, voll).
  Die Stufen sind auf der Webseite einstellbar. evcc setzt das Limit beim Abstecken zurück.
- Fahrzeuge ohne Ladestand zeigen keine Auto-Spalte mehr statt „0 %“.
- Webseite: Zeile *Automatisch* im Bereich *Updates*, Zeile *Ladelimit* im Status.

Geänderte Regressionstests: [RT-08](regression.md#rt-08), [RT-09](regression.md#rt-09),
[RT-15](regression.md#rt-15). Ablauf und Meldung der Ergebnisse: [TESTKONZEPT.md](TESTKONZEPT.md).

| ID | Titel | Prio |
|---|---|---|
| [T040-01](#t040-01) | Beschriftung über den Tasten | P1 |
| [T040-02](#t040-02) | Ladelimit in % (Fahrzeug mit Ladestand) | P1 |
| [T040-03](#t040-03) | Ladelimit in kWh (Fahrzeug ohne Ladestand) | P1 |
| [T040-04](#t040-04) | Ohne Fahrzeug | P2 |
| [T040-05](#t040-05) | Limit in evcc geändert | P2 |
| [T040-06](#t040-06) | Stufen auf der Webseite einstellen | P2 |
| [T040-07](#t040-07) | Fahrzeug ohne Ladestand: keine Auto-Spalte | P2 |
| [T040-08](#t040-08) | Tasten tauschen | P3 |
| [T040-09](#t040-09) | Zeile „Automatisch“ bei den Updates | P3 |

---

### T040-01
**Beschriftung über den Tasten** · P1

1. Display nach dem Update auf 0.4.0 ansehen (Foto im Testlauf anhängen).
2. Panel einmal neu starten und wieder ansehen.

**Erwartet:** Unten links „Modus“ mit dem farbigen Modus-Feld, unten rechts „Ladelimit“ mit dem
Wert in einem grauen Feld, jeweils über der zugehörigen Taste. Keine Pfeile oder Reste davon,
nichts abgeschnitten, der Fahrzeugname darüber gut lesbar.

### T040-02
**Ladelimit in % (Fahrzeug mit Ladestand)** · P1

Vorbedingung: Fahrzeug mit Ladestand angesteckt (z. B. Corsa).
1. Wert im Feld *Ladelimit* mit evcc vergleichen.
2. Rechte Taste mehrmals drücken, bis 100 % und danach wieder 50 % erscheint.
3. Gewünschtes Limit wieder einstellen.

**Erwartet:** 1. Das Panel zeigt das in evcc wirksame Limit in % (ohne eigenes Limit das Limit
des Fahrzeugs). 2. Jeder Druck: nächste Stufe, evcc übernimmt sie innerhalb weniger Sekunden;
nach 100 % folgt 50 %. Liegt das Limit zwischen zwei Stufen (z. B. 85 %), springt der erste Druck
auf die nächsthöhere (90 %).

### T040-03
**Ladelimit in kWh (Fahrzeug ohne Ladestand)** · P1

Vorbedingung: Fahrzeug ohne Ladestand angesteckt (z. B. Q4 e-tron).
1. Feld *Ladelimit* ansehen.
2. Rechte Taste mehrmals drücken: 5, 10, 20, 30, 40 kWh, voll, 5 kWh …
3. Wenn möglich bei 5 kWh im Modus *Sofort* laden lassen und beobachten, ob evcc nach 5 kWh stoppt.
4. Am Ende auf „voll“ stellen.

**Erwartet:** 1. „voll“, solange in evcc kein Energielimit gesetzt ist. 2. evcc zeigt jeweils
dasselbe Energielimit (bei „voll“ keins). 3. evcc beendet das Laden nach der eingestellten Menge.

### T040-04
**Ohne Fahrzeug** · P2

1. Fahrzeug abstecken, Feld *Ladelimit* ansehen. 2. Rechte Taste drücken.
3. Fahrzeug wieder anstecken.

**Erwartet:** 1. „-“ in grauer Schrift. 2. Nichts passiert, evcc bleibt unverändert (Webseite
*Letzte Taste*: „no vehicle connected“). 3. Das Limit erscheint wieder; ein vorher am Panel
gesetztes Limit hat evcc beim Abstecken zurückgesetzt.

### T040-05
**Limit in evcc geändert** · P2

1. In der evcc-Oberfläche das Ladelimit (bzw. Energielimit) des Ladepunkts ändern.

**Erwartet:** Das Panel zeigt den neuen Wert nach wenigen Sekunden.

### T040-06
**Stufen auf der Webseite einstellen** · P2

1. Webseite → *Anzeige* → *Ladelimit-Stufen in %* auf `60,80,100` setzen, speichern.
2. Mit einem Fahrzeug mit Ladestand die rechte Taste mehrmals drücken.
3. Ungültige Eingabe testen: `abc` speichern.
4. Standard wieder eintragen: `50,60,70,80,90,100` (und kWh `5,10,20,30,40,0`).

**Erwartet:** 2. Nur noch 60 → 80 → 100 → 60 … 3. Die vorherige Liste bleibt erhalten.
4. Wieder die Standardstufen.

### T040-07
**Fahrzeug ohne Ladestand: keine Auto-Spalte** · P2

1. Fahrzeug ohne Ladestand anstecken (Q4 e-tron).

**Erwartet:** Rechts keine Auto-Batterie und kein „0 %“, der Fahrzeugname steht unter den
Phasen-Blitzen. Mit einem Fahrzeug mit Ladestand ist die Auto-Spalte wie bisher da.
(Ab 0.5.0: mit gesetztem kWh-Limit erscheint die Spalte als Fortschritt, siehe
[T050-01](release-0.5.0.md#t050-01). Ohne Limit gilt dieser Test weiter.)

### T040-08
**Tasten tauschen** · P3

1. Webseite → *Anzeige* → „Tasten tauschen“ setzen, speichern.
2. Display ansehen, beide Tasten je einmal drücken.
3. Einstellung zurücksetzen.

**Erwartet:** 2. Die Beschriftungen tauschen die Seiten (links *Ladelimit*, rechts *Modus*), die
Tasten wirken entsprechend. 3. Wieder links *Modus*, rechts *Ladelimit*.

### T040-09
**Zeile „Automatisch“ bei den Updates** · P3

1. Webseite → *Updates* ansehen. 2. Automatische Updates abschalten, speichern, *Jetzt prüfen*.
3. Wieder einschalten.

**Erwartet:** 1. „Automatisch: ein (alle 12 Stunden)“. 2. „aus – nur von Hand“, auch nachdem
*Status* das Prüfergebnis zeigt. 3. Wieder „ein“.
